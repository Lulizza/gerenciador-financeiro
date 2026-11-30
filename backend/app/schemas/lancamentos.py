from datetime import date
from decimal import Decimal

from pydantic import BaseModel

from app.models import ModoRegra, OrigemRegra, TipoLancamento


class LancamentoSaida(BaseModel):
    id: int
    conta_id: int
    data: date
    descricao: str
    # Positivo, em reais, serializado como texto ("12.50") para não perder centavos.
    valor: Decimal
    tipo: TipoLancamento
    categoria_id: int
    categoria_manual: bool


class CorrecaoEntrada(BaseModel):
    categoria_id: int
    # Lembrar a escolha: lançamentos com a mesma descrição (sem os números) passam a
    # cair nessa categoria, inclusive os já importados que não foram escolhidos à mão.
    criar_regra: bool = True


class CorrecaoSaida(BaseModel):
    lancamento: LancamentoSaida
    # Outros lançamentos já importados que a nova regra mudou.
    qtd_outros_atualizados: int


class RegraSaida(BaseModel):
    id: int
    padrao: str
    modo: ModoRegra
    tipo: TipoLancamento
    categoria_id: int
    origem: OrigemRegra
