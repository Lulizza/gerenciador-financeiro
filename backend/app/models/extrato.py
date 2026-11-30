"""Conta, Mes, Importacao e Lancamento: os dados de cada pessoa.

Lancamento referencia Mes e Conta por chave composta (id, usuario_id). Assim o
próprio banco impede um lançamento de uma pessoa num mês ou conta de outra.
"""

from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, FormatoArquivo, TipoLancamento, UTCDateTime, agora, coluna_enum


class Conta(Base):
    """Apelido de uma origem de extrato ("Nubank"). Não guarda nenhum dado bancário."""

    __tablename__ = "conta"
    __table_args__ = (
        UniqueConstraint("usuario_id", "nome"),
        UniqueConstraint("id", "usuario_id"),
        CheckConstraint("length(nome) > 0", name="nome_nao_vazio"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuario.id", ondelete="CASCADE"), index=True
    )
    nome: Mapped[str] = mapped_column(String(40))
    criado_em: Mapped[datetime] = mapped_column(UTCDateTime(), default=agora)


class Mes(Base):
    """Página de um mês. Não há endpoint para apagar: os meses ficam para sempre."""

    __tablename__ = "mes"
    __table_args__ = (
        UniqueConstraint("usuario_id", "ano_mes"),
        UniqueConstraint("id", "usuario_id"),
        CheckConstraint(
            "length(ano_mes) = 7 AND substr(ano_mes, 5, 1) = '-'"
            " AND CAST(substr(ano_mes, 1, 4) AS INTEGER) BETWEEN 1900 AND 9999"
            " AND CAST(substr(ano_mes, 6, 2) AS INTEGER) BETWEEN 1 AND 12",
            name="ano_mes_valido",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuario.id", ondelete="CASCADE"), index=True
    )
    ano_mes: Mapped[str] = mapped_column(String(7))  # AAAA-MM
    criado_em: Mapped[datetime] = mapped_column(UTCDateTime(), default=agora)


class Importacao(Base):
    """Registro de um arquivo enviado. Só metadados: o conteúdo não é guardado."""

    __tablename__ = "importacao"
    __table_args__ = (
        ForeignKeyConstraint(
            ["conta_id", "usuario_id"], ["conta.id", "conta.usuario_id"], ondelete="RESTRICT"
        ),
        CheckConstraint("qtd_lidos >= 0 AND qtd_inseridos >= 0", name="quantidades"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuario.id", ondelete="CASCADE"), index=True
    )
    conta_id: Mapped[int] = mapped_column(Integer, index=True)
    nome_arquivo: Mapped[str] = mapped_column(String(255))
    formato: Mapped[FormatoArquivo] = mapped_column(coluna_enum(FormatoArquivo, "formato_arquivo"))
    qtd_lidos: Mapped[int] = mapped_column(Integer)
    qtd_inseridos: Mapped[int] = mapped_column(Integer)
    importado_em: Mapped[datetime] = mapped_column(UTCDateTime(), default=agora)


class Lancamento(Base):
    __tablename__ = "lancamento"
    __table_args__ = (
        ForeignKeyConstraint(
            ["mes_id", "usuario_id"], ["mes.id", "mes.usuario_id"], ondelete="RESTRICT"
        ),
        ForeignKeyConstraint(
            ["conta_id", "usuario_id"], ["conta.id", "conta.usuario_id"], ondelete="RESTRICT"
        ),
        # A deduplicação na mesclagem é garantida pelo banco, por mês e conta.
        UniqueConstraint("mes_id", "conta_id", "chave_dedup"),
        CheckConstraint("valor_centavos > 0", name="valor_positivo"),
        Index("ix_lancamento_usuario_mes_data", "usuario_id", "mes_id", "data"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuario.id", ondelete="CASCADE"))
    mes_id: Mapped[int] = mapped_column(Integer)
    conta_id: Mapped[int] = mapped_column(Integer, index=True)
    importacao_id: Mapped[int | None] = mapped_column(
        ForeignKey("importacao.id", ondelete="SET NULL"), index=True
    )
    data: Mapped[date] = mapped_column(Date)
    descricao: Mapped[str] = mapped_column(String(255))  # como veio do banco
    descricao_norm: Mapped[str] = mapped_column(String(255))  # usada pelas regras
    # Sempre positivo, em centavos; o sinal vem do tipo.
    valor_centavos: Mapped[int] = mapped_column(BigInteger)
    tipo: Mapped[TipoLancamento] = mapped_column(coluna_enum(TipoLancamento, "tipo_lancamento"))
    categoria_id: Mapped[int] = mapped_column(
        ForeignKey("categoria.id", ondelete="RESTRICT"), index=True
    )
    # Escolhida à mão: reaplicar regras não sobrescreve.
    categoria_manual: Mapped[bool] = mapped_column(Boolean, default=False)
    # sha256 de "fitid:<FITID>" ou de "h:data|valor|descricao|ocorrencia".
    chave_dedup: Mapped[str] = mapped_column(String(64))
    criado_em: Mapped[datetime] = mapped_column(UTCDateTime(), default=agora)
