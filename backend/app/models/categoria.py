from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import (
    Base,
    ModoRegra,
    OrigemRegra,
    TipoLancamento,
    UTCDateTime,
    agora,
    coluna_enum,
)


class Categoria(Base):
    """Categoria do lar: as duas pessoas usam o mesmo conjunto."""

    __tablename__ = "categoria"
    __table_args__ = (UniqueConstraint("lar_id", "tipo", "nome"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    lar_id: Mapped[int] = mapped_column(ForeignKey("lar.id", ondelete="CASCADE"), index=True)
    nome: Mapped[str] = mapped_column(String(40))
    tipo: Mapped[TipoLancamento] = mapped_column(coluna_enum(TipoLancamento, "tipo_lancamento"))
    # #RRGGBB. Nulo nas entradas: o layout usa a cor --in para todas.
    cor: Mapped[str | None] = mapped_column(String(7))
    # Categoria padrão, criada com o lar; não pode ser apagada.
    sistema: Mapped[bool] = mapped_column(Boolean, default=False)
    # Movimento entre as pessoas do lar; a visão conjunta ignora.
    interna: Mapped[bool] = mapped_column(Boolean, default=False)


class RegraCategoria(Base):
    """Regra de categorização.

    Padrão: vale para o lar todo (usuario_id nulo), modo "contem".
    Usuário: nasce de uma correção, vale só para quem corrigiu, modo "igual".
    """

    __tablename__ = "regra_categoria"
    __table_args__ = (
        UniqueConstraint("lar_id", "usuario_id", "tipo", "modo", "padrao"),
        CheckConstraint(
            "(origem = 'padrao' AND usuario_id IS NULL)"
            " OR (origem = 'usuario' AND usuario_id IS NOT NULL)",
            name="origem_x_usuario",
        ),
        CheckConstraint("length(padrao) > 0", name="padrao_nao_vazio"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    lar_id: Mapped[int] = mapped_column(ForeignKey("lar.id", ondelete="CASCADE"), index=True)
    usuario_id: Mapped[int | None] = mapped_column(
        ForeignKey("usuario.id", ondelete="CASCADE"), index=True
    )
    # Já normalizado: minúsculas, sem acento, espaços simples.
    padrao: Mapped[str] = mapped_column(String(120))
    modo: Mapped[ModoRegra] = mapped_column(coluna_enum(ModoRegra, "modo_regra"))
    tipo: Mapped[TipoLancamento] = mapped_column(coluna_enum(TipoLancamento, "tipo_lancamento"))
    categoria_id: Mapped[int] = mapped_column(
        ForeignKey("categoria.id", ondelete="CASCADE"), index=True
    )
    origem: Mapped[OrigemRegra] = mapped_column(coluna_enum(OrigemRegra, "origem_regra"))
    criado_em: Mapped[datetime] = mapped_column(UTCDateTime(), default=agora)
