"""Base declarativa, tipos e helpers comuns aos models."""

from datetime import UTC, datetime
from enum import Enum, StrEnum
from typing import Any

from sqlalchemy import DateTime, Dialect, MetaData, TypeDecorator
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import DeclarativeBase

# Nomes explícitos de constraints: necessários para o Alembic alterar tabelas no
# SQLite (modo batch) e para as migrations serem iguais no PostgreSQL.
CONVENCAO_NOMES = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=CONVENCAO_NOMES)


def agora() -> datetime:
    return datetime.now(UTC)


class UTCDateTime(TypeDecorator[datetime]):
    """Datetime sempre em UTC e com fuso, inclusive no SQLite (que não guarda fuso)."""

    impl = DateTime
    cache_ok = True

    def __init__(self) -> None:
        super().__init__(timezone=True)

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("datetime sem fuso horário")
        value = value.astimezone(UTC)
        return value.replace(tzinfo=None) if dialect.name == "sqlite" else value

    def process_result_value(self, value: Any, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def coluna_enum(enum_cls: type[Enum], nome: str) -> SAEnum:
    """Enum guardado como texto com CHECK: portável entre SQLite e PostgreSQL."""
    return SAEnum(
        enum_cls,
        name=nome,
        native_enum=False,
        create_constraint=True,
        length=20,
        values_callable=lambda e: [m.value for m in e],
        validate_strings=True,
    )


class TipoLancamento(StrEnum):
    ENTRADA = "entrada"
    SAIDA = "saida"


class OrigemRegra(StrEnum):
    PADRAO = "padrao"
    USUARIO = "usuario"


class ModoRegra(StrEnum):
    CONTEM = "contem"
    IGUAL = "igual"


class FormatoArquivo(StrEnum):
    OFX = "ofx"
    CSV = "csv"
    PDF = "pdf"
