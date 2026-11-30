from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

from app.models import TipoLancamento


class ContaEntrada(BaseModel):
    nome: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]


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
