from datetime import datetime

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UTCDateTime, agora
from app.models.usuario import Usuario


class Sessao(Base):
    """Sessão de login. O token fica só no cookie; aqui guardamos o sha256 dele."""

    __tablename__ = "sessao"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuario.id", ondelete="CASCADE"), index=True
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    criado_em: Mapped[datetime] = mapped_column(UTCDateTime(), default=agora)
    ultimo_uso_em: Mapped[datetime] = mapped_column(UTCDateTime(), default=agora)
    # Prazo máximo, contado do login. A inatividade é checada por ultimo_uso_em.
    expira_em: Mapped[datetime] = mapped_column(UTCDateTime())

    usuario: Mapped[Usuario] = relationship()
