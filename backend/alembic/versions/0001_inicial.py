"""inicial

Revision ID: 0001
Revises:
Create Date: 2026-11-27
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "lar",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("nome", sa.String(length=60), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_lar")),
    )
    op.create_table(
        "categoria",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("lar_id", sa.Integer(), nullable=False),
        sa.Column("nome", sa.String(length=40), nullable=False),
        sa.Column(
            "tipo",
            sa.Enum(
                "entrada",
                "saida",
                name="tipo_lancamento",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("cor", sa.String(length=7), nullable=True),
        sa.Column("sistema", sa.Boolean(), nullable=False),
        sa.Column("interna", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(
            ["lar_id"], ["lar.id"], name=op.f("fk_categoria_lar_id_lar"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_categoria")),
        sa.UniqueConstraint("lar_id", "tipo", "nome", name=op.f("uq_categoria_lar_id_tipo_nome")),
    )
    with op.batch_alter_table("categoria", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_categoria_lar_id"), ["lar_id"], unique=False)

    op.create_table(
        "usuario",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("lar_id", sa.Integer(), nullable=False),
        sa.Column("nome", sa.String(length=60), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("senha_hash", sa.String(length=255), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["lar_id"], ["lar.id"], name=op.f("fk_usuario_lar_id_lar"), ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_usuario")),
        sa.UniqueConstraint("email", name=op.f("uq_usuario_email")),
    )
    with op.batch_alter_table("usuario", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_usuario_lar_id"), ["lar_id"], unique=False)

    op.create_table(
        "conta",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("usuario_id", sa.Integer(), nullable=False),
        sa.Column("nome", sa.String(length=40), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("length(nome) > 0", name=op.f("ck_conta_nome_nao_vazio")),
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["usuario.id"],
            name=op.f("fk_conta_usuario_id_usuario"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_conta")),
        sa.UniqueConstraint("id", "usuario_id", name=op.f("uq_conta_id_usuario_id")),
        sa.UniqueConstraint("usuario_id", "nome", name=op.f("uq_conta_usuario_id_nome")),
    )
    with op.batch_alter_table("conta", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_conta_usuario_id"), ["usuario_id"], unique=False)

    op.create_table(
        "mes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("usuario_id", sa.Integer(), nullable=False),
        sa.Column("ano_mes", sa.String(length=7), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "length(ano_mes) = 7 AND substr(ano_mes, 5, 1) = '-' AND CAST(substr(ano_mes, 1, 4) AS INTEGER) BETWEEN 1900 AND 9999 AND CAST(substr(ano_mes, 6, 2) AS INTEGER) BETWEEN 1 AND 12",
            name=op.f("ck_mes_ano_mes_valido"),
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["usuario.id"],
            name=op.f("fk_mes_usuario_id_usuario"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_mes")),
        sa.UniqueConstraint("id", "usuario_id", name=op.f("uq_mes_id_usuario_id")),
        sa.UniqueConstraint("usuario_id", "ano_mes", name=op.f("uq_mes_usuario_id_ano_mes")),
    )
    with op.batch_alter_table("mes", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_mes_usuario_id"), ["usuario_id"], unique=False)

    op.create_table(
        "regra_categoria",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("lar_id", sa.Integer(), nullable=False),
        sa.Column("usuario_id", sa.Integer(), nullable=True),
        sa.Column("padrao", sa.String(length=120), nullable=False),
        sa.Column(
            "modo",
            sa.Enum(
                "contem",
                "igual",
                name="modo_regra",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column(
            "tipo",
            sa.Enum(
                "entrada",
                "saida",
                name="tipo_lancamento",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("categoria_id", sa.Integer(), nullable=False),
        sa.Column(
            "origem",
            sa.Enum(
                "padrao",
                "usuario",
                name="origem_regra",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "(origem = 'padrao' AND usuario_id IS NULL) OR (origem = 'usuario' AND usuario_id IS NOT NULL)",
            name=op.f("ck_regra_categoria_origem_x_usuario"),
        ),
        sa.CheckConstraint("length(padrao) > 0", name=op.f("ck_regra_categoria_padrao_nao_vazio")),
        sa.ForeignKeyConstraint(
            ["categoria_id"],
            ["categoria.id"],
            name=op.f("fk_regra_categoria_categoria_id_categoria"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["lar_id"], ["lar.id"], name=op.f("fk_regra_categoria_lar_id_lar"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["usuario.id"],
            name=op.f("fk_regra_categoria_usuario_id_usuario"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_regra_categoria")),
        sa.UniqueConstraint(
            "lar_id",
            "usuario_id",
            "tipo",
            "modo",
            "padrao",
            name=op.f("uq_regra_categoria_lar_id_usuario_id_tipo_modo_padrao"),
        ),
    )
    with op.batch_alter_table("regra_categoria", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_regra_categoria_categoria_id"), ["categoria_id"], unique=False
        )
        batch_op.create_index(batch_op.f("ix_regra_categoria_lar_id"), ["lar_id"], unique=False)
        batch_op.create_index(
            batch_op.f("ix_regra_categoria_usuario_id"), ["usuario_id"], unique=False
        )

    op.create_table(
        "sessao",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("usuario_id", sa.Integer(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ultimo_uso_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expira_em", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["usuario.id"],
            name=op.f("fk_sessao_usuario_id_usuario"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sessao")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_sessao_token_hash")),
    )
    with op.batch_alter_table("sessao", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_sessao_usuario_id"), ["usuario_id"], unique=False)

    op.create_table(
        "importacao",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("usuario_id", sa.Integer(), nullable=False),
        sa.Column("conta_id", sa.Integer(), nullable=False),
        sa.Column("nome_arquivo", sa.String(length=255), nullable=False),
        sa.Column(
            "formato",
            sa.Enum(
                "ofx",
                "csv",
                "pdf",
                name="formato_arquivo",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("qtd_lidos", sa.Integer(), nullable=False),
        sa.Column("qtd_inseridos", sa.Integer(), nullable=False),
        sa.Column("importado_em", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "qtd_lidos >= 0 AND qtd_inseridos >= 0", name=op.f("ck_importacao_quantidades")
        ),
        sa.ForeignKeyConstraint(
            ["conta_id", "usuario_id"],
            ["conta.id", "conta.usuario_id"],
            name=op.f("fk_importacao_conta_id_usuario_id_conta"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["usuario.id"],
            name=op.f("fk_importacao_usuario_id_usuario"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_importacao")),
    )
    with op.batch_alter_table("importacao", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_importacao_conta_id"), ["conta_id"], unique=False)
        batch_op.create_index(batch_op.f("ix_importacao_usuario_id"), ["usuario_id"], unique=False)

    op.create_table(
        "lancamento",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("usuario_id", sa.Integer(), nullable=False),
        sa.Column("mes_id", sa.Integer(), nullable=False),
        sa.Column("conta_id", sa.Integer(), nullable=False),
        sa.Column("importacao_id", sa.Integer(), nullable=True),
        sa.Column("data", sa.Date(), nullable=False),
        sa.Column("descricao", sa.String(length=255), nullable=False),
        sa.Column("descricao_norm", sa.String(length=255), nullable=False),
        sa.Column("valor_centavos", sa.BigInteger(), nullable=False),
        sa.Column(
            "tipo",
            sa.Enum(
                "entrada",
                "saida",
                name="tipo_lancamento",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("categoria_id", sa.Integer(), nullable=False),
        sa.Column("categoria_manual", sa.Boolean(), nullable=False),
        sa.Column("chave_dedup", sa.String(length=64), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("valor_centavos > 0", name=op.f("ck_lancamento_valor_positivo")),
        sa.ForeignKeyConstraint(
            ["categoria_id"],
            ["categoria.id"],
            name=op.f("fk_lancamento_categoria_id_categoria"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["conta_id", "usuario_id"],
            ["conta.id", "conta.usuario_id"],
            name=op.f("fk_lancamento_conta_id_usuario_id_conta"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["importacao_id"],
            ["importacao.id"],
            name=op.f("fk_lancamento_importacao_id_importacao"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["mes_id", "usuario_id"],
            ["mes.id", "mes.usuario_id"],
            name=op.f("fk_lancamento_mes_id_usuario_id_mes"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["usuario.id"],
            name=op.f("fk_lancamento_usuario_id_usuario"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_lancamento")),
        sa.UniqueConstraint(
            "mes_id",
            "conta_id",
            "chave_dedup",
            name=op.f("uq_lancamento_mes_id_conta_id_chave_dedup"),
        ),
    )
    with op.batch_alter_table("lancamento", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_lancamento_categoria_id"), ["categoria_id"], unique=False
        )
        batch_op.create_index(batch_op.f("ix_lancamento_conta_id"), ["conta_id"], unique=False)
        batch_op.create_index(
            batch_op.f("ix_lancamento_importacao_id"), ["importacao_id"], unique=False
        )
        batch_op.create_index(
            "ix_lancamento_usuario_mes_data", ["usuario_id", "mes_id", "data"], unique=False
        )


def downgrade() -> None:
    with op.batch_alter_table("lancamento", schema=None) as batch_op:
        batch_op.drop_index("ix_lancamento_usuario_mes_data")
        batch_op.drop_index(batch_op.f("ix_lancamento_importacao_id"))
        batch_op.drop_index(batch_op.f("ix_lancamento_conta_id"))
        batch_op.drop_index(batch_op.f("ix_lancamento_categoria_id"))

    op.drop_table("lancamento")
    with op.batch_alter_table("importacao", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_importacao_usuario_id"))
        batch_op.drop_index(batch_op.f("ix_importacao_conta_id"))

    op.drop_table("importacao")
    with op.batch_alter_table("sessao", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_sessao_usuario_id"))

    op.drop_table("sessao")
    with op.batch_alter_table("regra_categoria", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_regra_categoria_usuario_id"))
        batch_op.drop_index(batch_op.f("ix_regra_categoria_lar_id"))
        batch_op.drop_index(batch_op.f("ix_regra_categoria_categoria_id"))

    op.drop_table("regra_categoria")
    with op.batch_alter_table("mes", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_mes_usuario_id"))

    op.drop_table("mes")
    with op.batch_alter_table("conta", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_conta_usuario_id"))

    op.drop_table("conta")
    with op.batch_alter_table("usuario", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_usuario_lar_id"))

    op.drop_table("usuario")
    with op.batch_alter_table("categoria", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_categoria_lar_id"))

    op.drop_table("categoria")
    op.drop_table("lar")
