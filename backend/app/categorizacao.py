"""Categorização automática de lançamentos.

Ordem de decisão, para um lançamento de um tipo (entrada ou saída):

1. Regra da pessoa (nasce quando ela corrige uma categoria): a descrição, sem os
   números, é igual ao padrão. Números saem porque mudam a cada mês
   ("IFOOD *4521", "PARCELA 3/10") e a correção deve valer para os próximos.
2. Regra padrão do lar: o padrão aparece na descrição, começando numa palavra
   ("posto" pega "POSTO SHELL", não "COMPOSTO"). Se mais de uma
   serve, ganha a de padrão mais longo, a mais específica ("13o salario" vence
   "salario").
3. Nenhuma serve: "Outros" (saída) ou "Outras entradas" (entrada).
"""

import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Categoria,
    ModoRegra,
    OrigemRegra,
    RegraCategoria,
    TipoLancamento,
    Usuario,
)
from app.seed import PADRAO_ENTRADA, PADRAO_SAIDA

_DIGITOS = re.compile(r"\d+")
_SOBRA = re.compile(r"(?:\s*[^\w\s]+\s*)+$|^(?:\s*[^\w\s]+\s*)+")
_ESPACOS = re.compile(r"\s+")


def chave_descricao(descricao_norm: str) -> str:
    """Descrição normalizada sem números, para as regras da pessoa."""
    sem_numeros = _ESPACOS.sub(" ", _DIGITOS.sub("", descricao_norm)).strip()
    return _SOBRA.sub("", sem_numeros).strip()[:120]


def _no_inicio_de_palavra(padrao: str) -> re.Pattern[str]:
    return re.compile(r"(?<![a-z0-9])" + re.escape(padrao))


class Categorizador:
    """Carrega as regras uma vez e categoriza muitos lançamentos (uma importação)."""

    def __init__(self, db: Session, usuario: Usuario) -> None:
        regras = db.scalars(
            select(RegraCategoria).where(
                RegraCategoria.lar_id == usuario.lar_id,
                (RegraCategoria.usuario_id == usuario.id)
                | (RegraCategoria.origem == OrigemRegra.PADRAO),
            )
        ).all()
        self._iguais: dict[tuple[TipoLancamento, str], int] = {}
        # (tamanho do padrão, regex, categoria)
        self._contem: dict[TipoLancamento, list[tuple[int, re.Pattern[str], int]]] = {
            t: [] for t in TipoLancamento
        }
        for r in sorted(regras, key=lambda r: r.id):
            if r.modo == ModoRegra.IGUAL:
                self._iguais[(r.tipo, r.padrao)] = r.categoria_id
            else:
                self._contem[r.tipo].append(
                    (len(r.padrao), _no_inicio_de_palavra(r.padrao), r.categoria_id)
                )
        for lista in self._contem.values():
            # Estável: no empate de tamanho fica a regra de id menor.
            lista.sort(key=lambda p: -p[0])

        self._padrao = {}
        for tipo, nome in (
            (TipoLancamento.SAIDA, PADRAO_SAIDA),
            (TipoLancamento.ENTRADA, PADRAO_ENTRADA),
        ):
            cid = db.scalar(
                select(Categoria.id).where(
                    Categoria.lar_id == usuario.lar_id,
                    Categoria.tipo == tipo,
                    Categoria.nome == nome,
                )
            )
            if cid is None:
                raise RuntimeError(f"lar {usuario.lar_id} sem a categoria padrão de {tipo}")
            self._padrao[tipo] = cid

    def categoria(self, tipo: TipoLancamento, descricao_norm: str) -> int:
        chave = chave_descricao(descricao_norm)
        if chave and (cid := self._iguais.get((tipo, chave))) is not None:
            return cid
        for _, padrao, cid in self._contem[tipo]:
            if padrao.search(descricao_norm):
                return cid
        return self._padrao[tipo]
