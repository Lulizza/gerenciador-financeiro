"""Grava os lançamentos lidos de um extrato.

Cada lançamento vai para o mês da própria data: um extrato de 15/10 a 14/11 alimenta
outubro e novembro. Se a conta já tem lançamentos num desses meses, quem chama
precisa escolher entre substituir (apaga os da conta naquele mês) e mesclar
(acrescenta só os que ainda não estão lá). Outras contas no mesmo mês não mudam.
"""

import hashlib
from collections import Counter
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.dinheiro import decimal_para_centavos
from app.importacao.texto import limpar, normalizar
from app.importacao.tipos import ArquivoInvalido, LancamentoLido
from app.models import (
    Categoria,
    Conta,
    FormatoArquivo,
    Importacao,
    Lancamento,
    Mes,
    TipoLancamento,
    Usuario,
)
from app.seed import PADRAO_ENTRADA, PADRAO_SAIDA

MAX_LANCAMENTOS = 10_000
# R$ 10 bilhões: acima disso é erro de leitura, não lançamento.
VALOR_MAXIMO = Decimal("10000000000")
_SEM_DESCRICAO = "(sem descrição)"


class ModoImportacao(StrEnum):
    SUBSTITUIR = "substituir"
    MESCLAR = "mesclar"


class MesesJaImportados(Exception):
    def __init__(self, meses: list[str]) -> None:
        super().__init__("meses já importados")
        self.meses = meses


@dataclass(frozen=True)
class MesImportado:
    ano_mes: str
    qtd_lidos: int
    qtd_inseridos: int


@dataclass(frozen=True)
class ResultadoImportacao:
    importacao: Importacao
    inicio: date
    fim: date
    qtd_ignorados: int
    meses: list[MesImportado]


@dataclass(frozen=True)
class _Novo:
    data: date
    descricao: str
    descricao_norm: str
    centavos: int
    tipo: TipoLancamento
    chave: str


def ano_mes(d: date) -> str:
    return f"{d.year:04d}-{d.month:02d}"


def _sha(texto: str) -> str:
    return hashlib.sha256(texto.encode()).hexdigest()


def _preparar(lidos: list[LancamentoLido]) -> tuple[list[_Novo], int]:
    """Valida, normaliza e calcula a chave de cada lançamento. Devolve (novos, ignorados).

    Chave: FITID quando o banco manda um que não se repete no arquivo; senão
    data|valor|descrição|ocorrência, para dois cafés iguais no mesmo dia continuarem
    sendo dois, e o mesmo arquivo enviado de novo dar as mesmas chaves.
    """
    if len(lidos) > MAX_LANCAMENTOS:
        raise ArquivoInvalido(f"O extrato tem mais de {MAX_LANCAMENTOS} lançamentos.")

    fitids = Counter(lido.fitid for lido in lidos if lido.fitid)
    ocorrencias: Counter[tuple[date, int, str]] = Counter()
    novos, ignorados = [], 0
    for lido in lidos:
        if not 1900 <= lido.data.year <= 9999:
            raise ArquivoInvalido("O extrato tem uma data fora do intervalo aceito.")
        if abs(lido.valor) >= VALOR_MAXIMO:
            raise ArquivoInvalido("O extrato tem um valor alto demais para ser um lançamento.")
        if lido.valor == 0:
            ignorados += 1
            continue

        centavos = decimal_para_centavos(lido.valor)
        descricao = limpar(lido.descricao)[:255] or _SEM_DESCRICAO
        norm = normalizar(descricao)[:255]
        if lido.fitid and fitids[lido.fitid] == 1:
            chave = _sha(f"fitid:{lido.fitid}")
        else:
            ocorrencias[(lido.data, centavos, norm)] += 1
            n = ocorrencias[(lido.data, centavos, norm)]
            chave = _sha(f"h:{lido.data.isoformat()}|{centavos}|{norm}|{n}")
        novos.append(
            _Novo(
                data=lido.data,
                descricao=descricao,
                descricao_norm=norm,
                centavos=abs(centavos),
                tipo=TipoLancamento.ENTRADA if centavos > 0 else TipoLancamento.SAIDA,
                chave=chave,
            )
        )
    if not novos:
        raise ArquivoInvalido("O extrato não tem lançamentos com valor.")
    return novos, ignorados


def _categorias_padrao(db: Session, lar_id: int) -> dict[TipoLancamento, int]:
    """Categoria de quem nenhuma regra reconhece. As regras chegam na Fase 3."""
    nomes = {TipoLancamento.SAIDA: PADRAO_SAIDA, TipoLancamento.ENTRADA: PADRAO_ENTRADA}
    ids = {}
    for tipo, nome in nomes.items():
        cid = db.scalar(
            select(Categoria.id).where(
                Categoria.lar_id == lar_id, Categoria.tipo == tipo, Categoria.nome == nome
            )
        )
        if cid is None:
            raise RuntimeError(f"lar {lar_id} sem a categoria padrão de {tipo}")
        ids[tipo] = cid
    return ids


def importar(
    db: Session,
    usuario: Usuario,
    conta: Conta,
    nome_arquivo: str,
    formato: FormatoArquivo,
    lidos: list[LancamentoLido],
    modo: ModoImportacao | None,
) -> ResultadoImportacao:
    """Grava sem commit: quem chama faz o commit (ou rollback)."""
    novos, ignorados = _preparar(lidos)
    por_mes: dict[str, list[_Novo]] = {}
    for n in sorted(novos, key=lambda n: n.data):
        por_mes.setdefault(ano_mes(n.data), []).append(n)

    meses = {
        m.ano_mes: m
        for m in db.scalars(
            select(Mes).where(Mes.usuario_id == usuario.id, Mes.ano_mes.in_(por_mes))
        )
    }
    ids_existentes = [m.id for m in meses.values()]
    meses_com_dados = set(
        db.scalars(
            select(Lancamento.mes_id)
            .where(
                Lancamento.usuario_id == usuario.id,
                Lancamento.conta_id == conta.id,
                Lancamento.mes_id.in_(ids_existentes),
            )
            .distinct()
        )
    )
    conflitos = sorted(am for am, m in meses.items() if m.id in meses_com_dados)
    if conflitos and modo is None:
        raise MesesJaImportados(conflitos)

    chaves_existentes: set[tuple[int, str]] = set()
    if conflitos and modo == ModoImportacao.SUBSTITUIR:
        db.execute(
            delete(Lancamento).where(
                Lancamento.usuario_id == usuario.id,
                Lancamento.conta_id == conta.id,
                Lancamento.mes_id.in_([meses[am].id for am in conflitos]),
            )
        )
    elif conflitos:
        linhas = db.execute(
            select(Lancamento.mes_id, Lancamento.chave_dedup).where(
                Lancamento.usuario_id == usuario.id,
                Lancamento.conta_id == conta.id,
                Lancamento.mes_id.in_([meses[am].id for am in conflitos]),
            )
        )
        chaves_existentes = {(mes_id, chave) for mes_id, chave in linhas}

    for am in por_mes:
        if am not in meses:
            meses[am] = Mes(usuario_id=usuario.id, ano_mes=am)
            db.add(meses[am])
    importacao = Importacao(
        usuario_id=usuario.id,
        conta_id=conta.id,
        nome_arquivo=nome_arquivo[:255],
        formato=formato,
        qtd_lidos=len(lidos),
        qtd_inseridos=0,
    )
    db.add(importacao)
    db.flush()

    categorias = _categorias_padrao(db, usuario.lar_id)
    resumo = []
    for am, lista in por_mes.items():
        mes_id = meses[am].id
        inserir = [n for n in lista if (mes_id, n.chave) not in chaves_existentes]
        db.add_all(
            Lancamento(
                usuario_id=usuario.id,
                mes_id=mes_id,
                conta_id=conta.id,
                importacao_id=importacao.id,
                data=n.data,
                descricao=n.descricao,
                descricao_norm=n.descricao_norm,
                valor_centavos=n.centavos,
                tipo=n.tipo,
                categoria_id=categorias[n.tipo],
                chave_dedup=n.chave,
            )
            for n in inserir
        )
        resumo.append(MesImportado(am, len(lista), len(inserir)))

    importacao.qtd_inseridos = sum(m.qtd_inseridos for m in resumo)
    db.flush()
    return ResultadoImportacao(
        importacao=importacao,
        inicio=min(n.data for n in novos),
        fim=max(n.data for n in novos),
        qtd_ignorados=ignorados,
        meses=resumo,
    )
