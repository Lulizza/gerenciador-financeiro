from pydantic import BaseModel, ConfigDict

from app.models import TipoLancamento


class ContaSaida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str


class CategoriaSaida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    tipo: TipoLancamento
    cor: str | None
    interna: bool
