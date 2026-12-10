from datetime import date

from pydantic import BaseModel

from app.models import FormatoArquivo


class MesImportadoSaida(BaseModel):
    ano_mes: str
    qtd_lidos: int
    qtd_inseridos: int


class ImportacaoSaida(BaseModel):
    id: int
    conta_id: int
    formato: FormatoArquivo
    qtd_lidos: int
    qtd_inseridos: int
    # Lançamentos com valor zero, que não entram.
    qtd_ignorados: int
    inicio: date
    fim: date
    meses: list[MesImportadoSaida]
