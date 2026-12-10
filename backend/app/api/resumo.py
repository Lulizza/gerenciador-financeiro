"""Meses, resumo do mês e lista de lançamentos.

Totais e porcentagens são calculados na hora a partir dos lançamentos (SUM no
banco, em centavos), nunca guardados.
"""

from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query
from sqlalchemy import case, func, select

from app.api.deps import Db, UsuarioAtual
from app.api.lancamentos import lancamento_saida
from app.dinheiro import centavos_para_decimal as reais
from app.models import Categoria, Lancamento, Mes, TipoLancamento, Usuario
from app.schemas.resumo import (
    CategoriaResumoSaida,
    LancamentosMesSaida,
    MesListaSaida,
    ResumoMesSaida,
    TotalSaida,
)

router = APIRouter(prefix="/api/meses", tags=["resumo"])

AnoMes = Annotated[str, Path(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")]

_ENTRA = case((Lancamento.tipo == TipoLancamento.ENTRADA, Lancamento.valor_centavos), else_=0)
_SAI = case((Lancamento.tipo == TipoLancamento.SAIDA, Lancamento.valor_centavos), else_=0)


def _mes_anterior_calendario(ano_mes: str) -> str:
    ano, mes = (int(x) for x in ano_mes.split("-"))
    return f"{ano - 1:04d}-12" if mes == 1 else f"{ano:04d}-{mes - 1:02d}"


def _totais_por_mes(db: Db, usuario: Usuario) -> list[tuple[str, int, int, int]]:
    """(ano_mes, entradas, saídas, quantidade) de cada mês, do mais novo ao mais antigo.

    Valores em centavos.
    """
    linhas = db.execute(
        select(
            Mes.ano_mes,
            func.coalesce(func.sum(_ENTRA), 0),
            func.coalesce(func.sum(_SAI), 0),
            func.count(Lancamento.id),
        )
        .outerjoin(Lancamento, Lancamento.mes_id == Mes.id)
        .where(Mes.usuario_id == usuario.id)
        .group_by(Mes.id, Mes.ano_mes)
        .order_by(Mes.ano_mes.desc())
    )
    return [(am, int(e), int(s), int(n)) for am, e, s, n in linhas]


@router.get("", response_model=list[MesListaSaida])
def listar_meses(usuario: UsuarioAtual, db: Db) -> list[MesListaSaida]:
    return [
        MesListaSaida(
            ano_mes=am,
            saldo=reais(e - s),
            total_entradas=reais(e),
            total_saidas=reais(s),
            qtd_lancamentos=n,
        )
        for am, e, s, n in _totais_por_mes(db, usuario)
    ]


def _buscar_mes(db: Db, usuario: Usuario, ano_mes: str) -> Mes:
    mes = db.scalar(select(Mes).where(Mes.usuario_id == usuario.id, Mes.ano_mes == ano_mes))
    if mes is None:
        raise HTTPException(404, "Mês não encontrado.")
    return mes


def _por_categoria(
    linhas: Sequence[tuple[int, str, str | None, int, int]], total: int
) -> list[CategoriaResumoSaida]:
    """Do maior para o menor; empate por nome."""
    ordenadas = sorted(linhas, key=lambda x: (-x[3], x[1]))
    return [
        CategoriaResumoSaida(
            categoria_id=cid,
            nome=nome,
            cor=cor,
            total=reais(soma),
            qtd=qtd,
            porcentagem=round(soma * 100 / total, 1) if total else 0.0,
        )
        for cid, nome, cor, soma, qtd in ordenadas
    ]


@router.get("/{ano_mes}", response_model=ResumoMesSaida)
def resumo_mes(ano_mes: AnoMes, usuario: UsuarioAtual, db: Db) -> ResumoMesSaida:
    mes = _buscar_mes(db, usuario, ano_mes)

    linhas = db.execute(
        select(
            Lancamento.tipo,
            Categoria.id,
            Categoria.nome,
            Categoria.cor,
            func.sum(Lancamento.valor_centavos),
            func.count(Lancamento.id),
        )
        .join(Categoria, Categoria.id == Lancamento.categoria_id)
        .where(Lancamento.usuario_id == usuario.id, Lancamento.mes_id == mes.id)
        .group_by(Lancamento.tipo, Categoria.id, Categoria.nome, Categoria.cor)
    ).all()
    grupos: dict[TipoLancamento, list[tuple[int, str, str | None, int, int]]] = {
        t: [] for t in TipoLancamento
    }
    for tipo, cid, nome, cor, soma, qtd in linhas:
        grupos[tipo].append((cid, nome, cor, int(soma), int(qtd)))

    def total(tipo: TipoLancamento) -> tuple[int, int]:
        return sum(x[3] for x in grupos[tipo]), sum(x[4] for x in grupos[tipo])

    (entradas, qtd_e), (saidas, qtd_s) = total(TipoLancamento.ENTRADA), total(TipoLancamento.SAIDA)
    saldo = entradas - saidas

    todos = _totais_por_mes(db, usuario)  # do mais novo ao mais antigo
    nomes = [am for am, *_ in todos]
    i = nomes.index(ano_mes)
    anterior_cal = _mes_anterior_calendario(ano_mes)
    saldo_anterior = next((e - s for am, e, s, _ in todos if am == anterior_cal), None)

    por_saida = _por_categoria(grupos[TipoLancamento.SAIDA], saidas)
    return ResumoMesSaida(
        ano_mes=ano_mes,
        saldo=reais(saldo),
        entradas=TotalSaida(total=reais(entradas), qtd=qtd_e),
        saidas=TotalSaida(total=reais(saidas), qtd=qtd_s),
        diferenca_mes_anterior=None if saldo_anterior is None else reais(saldo - saldo_anterior),
        saidas_por_categoria=por_saida,
        entradas_por_categoria=_por_categoria(grupos[TipoLancamento.ENTRADA], entradas),
        maior_gasto=por_saida[0] if por_saida else None,
        mes_anterior=nomes[i + 1] if i + 1 < len(nomes) else None,
        mes_seguinte=nomes[i - 1] if i > 0 else None,
    )


@router.get("/{ano_mes}/lancamentos", response_model=LancamentosMesSaida)
def lancamentos_mes(
    ano_mes: AnoMes,
    usuario: UsuarioAtual,
    db: Db,
    tipo: Annotated[TipoLancamento | None, Query()] = None,
) -> LancamentosMesSaida:
    """Do mais recente para o mais antigo. Um mês tem no máximo alguns milhares."""
    mes = _buscar_mes(db, usuario, ano_mes)
    consulta = select(Lancamento).where(
        Lancamento.usuario_id == usuario.id, Lancamento.mes_id == mes.id
    )
    if tipo is not None:
        consulta = consulta.where(Lancamento.tipo == tipo)
    lancs = db.scalars(consulta.order_by(Lancamento.data.desc(), Lancamento.id.desc())).all()
    return LancamentosMesSaida(
        ano_mes=ano_mes, tipo=tipo, lancamentos=[lancamento_saida(x) for x in lancs]
    )
