from datetime import datetime

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UTCDateTime, agora


class Lar(Base):
    """Agrupa as pessoas que compartilham categorias e a visão conjunta."""

    __tablename__ = "lar"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(60))
    criado_em: Mapped[datetime] = mapped_column(UTCDateTime(), default=agora)

    usuarios: Mapped[list["Usuario"]] = relationship(back_populates="lar")


class Usuario(Base):
    __tablename__ = "usuario"

    id: Mapped[int] = mapped_column(primary_key=True)
    lar_id: Mapped[int] = mapped_column(ForeignKey("lar.id", ondelete="RESTRICT"), index=True)
    nome: Mapped[str] = mapped_column(String(60))
    # Guardado sempre em minúsculas (ver seguranca.senha.normalizar_email).
    email: Mapped[str] = mapped_column(String(254), unique=True)
    senha_hash: Mapped[str] = mapped_column(String(255))
    criado_em: Mapped[datetime] = mapped_column(UTCDateTime(), default=agora)

    lar: Mapped[Lar] = relationship(back_populates="usuarios")
