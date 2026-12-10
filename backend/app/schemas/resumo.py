"""Respostas do resumo. Dinheiro sai como texto ("1234.56") para não perder centavos."""

from decimal import Decimal

from pydantic import BaseModel

from app.models import TipoLancamento
from app.schemas.lancamentos import LancamentoSaida


class MesListaSaida(BaseModel):
    """Um item da lista lateral (computador) ou dos botões de mês (celular)."""

    ano_mes: str
    saldo: Decimal
    total_entradas: Decimal
    total_saidas: Decimal
    qtd_lancamentos: int


class TotalSaida(BaseModel):
    total: Decimal
    qtd: int


class CategoriaResumoSaida(BaseModel):
    categoria_id: int
    nome: str
    cor: str | None
    total: Decimal
    qtd: int
    # Porcentagem do total do tipo, com uma casa (soma 100 a menos de arredondamento).
    porcentagem: float


class ResumoMesSaida(BaseModel):
    ano_mes: str
    saldo: Decimal
    entradas: TotalSaida
    saidas: TotalSaida
    # Saldo deste mês menos o do mês anterior. Nulo se não há o mês anterior.
    diferenca_mes_anterior: Decimal | None
    saidas_por_categoria: list[CategoriaResumoSaida]
    entradas_por_categoria: list[CategoriaResumoSaida]
    # Categoria de saída com o maior total. Nula se não há saídas.
    maior_gasto: CategoriaResumoSaida | None
    # Meses vizinhos que existem, para as setas. Nulos nas pontas.
    mes_anterior: str | None
    mes_seguinte: str | None


class LancamentosMesSaida(BaseModel):
    ano_mes: str
    tipo: TipoLancamento | None
    lancamentos: list[LancamentoSaida]
