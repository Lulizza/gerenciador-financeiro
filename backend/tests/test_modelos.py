"""As regras de integridade estão no esquema, não só no código."""

from datetime import date

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, StatementError
from sqlalchemy.orm import Session

from app.models import (
    Categoria,
    Conta,
    Lancamento,
    Mes,
    ModoRegra,
    OrigemRegra,
    RegraCategoria,
    TipoLancamento,
    Usuario,
)
from app.seed import CATEGORIA_INTERNA, criar_lar


def _usuario(db: Session, lar_id: int, email: str) -> Usuario:
    u = Usuario(lar_id=lar_id, nome=email.split("@")[0], email=email, senha_hash="x")
    db.add(u)
    db.flush()
    return u


@pytest.fixture
def cenario(db: Session):
    lar = criar_lar(db, "Casa")
    a = _usuario(db, lar.id, "a@ex.com")
    b = _usuario(db, lar.id, "b@ex.com")
    conta_a = Conta(usuario_id=a.id, nome="Nubank")
    mes_a = Mes(usuario_id=a.id, ano_mes="2026-10")
    db.add_all([conta_a, mes_a])
    db.flush()
    cat = db.scalar(
        select(Categoria).where(Categoria.lar_id == lar.id, Categoria.nome == "Moradia")
    )
    db.commit()
    return {"lar": lar, "a": a, "b": b, "conta_a": conta_a, "mes_a": mes_a, "cat": cat}


def _lanc(c, **kw) -> Lancamento:
    base = dict(
        usuario_id=c["a"].id,
        mes_id=c["mes_a"].id,
        conta_id=c["conta_a"].id,
        data=date(2026, 10, 6),
        descricao="Aluguel",
        descricao_norm="aluguel",
        valor_centavos=95000,
        tipo=TipoLancamento.SAIDA,
        categoria_id=c["cat"].id,
        chave_dedup="h" * 64,
    )
    base.update(kw)
    return Lancamento(**base)


def test_criar_lar_cria_categorias_padrao(db: Session, cenario):
    cats = db.scalars(select(Categoria).where(Categoria.lar_id == cenario["lar"].id)).all()
    saidas = {c.nome for c in cats if c.tipo == TipoLancamento.SAIDA}
    entradas = {c.nome for c in cats if c.tipo == TipoLancamento.ENTRADA}
    assert {"Moradia", "Alimentação", "Outros", CATEGORIA_INTERNA} <= saidas
    assert {"Salário", "Outras entradas", CATEGORIA_INTERNA} <= entradas
    assert all(c.sistema for c in cats)
    assert {c.nome for c in cats if c.interna} == {CATEGORIA_INTERNA}


def test_lancamento_valido(db: Session, cenario):
    db.add(_lanc(cenario))
    db.commit()


def test_valor_zero_ou_negativo_recusado(db: Session, cenario):
    for v in (0, -100):
        db.add(_lanc(cenario, valor_centavos=v))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()


def test_lancamento_no_mes_de_outra_pessoa_recusado(db: Session, cenario):
    # mes_a é da pessoa A; o lançamento diz ser da B.
    conta_b = Conta(usuario_id=cenario["b"].id, nome="Itaú")
    db.add(conta_b)
    db.flush()
    db.add(_lanc(cenario, usuario_id=cenario["b"].id, conta_id=conta_b.id))
    with pytest.raises(IntegrityError):
        db.commit()


def test_dedup_por_mes_e_conta(db: Session, cenario):
    db.add(_lanc(cenario))
    db.commit()
    db.add(_lanc(cenario))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()

    # A mesma chave em outra conta do mesmo mês é outro lançamento.
    outra = Conta(usuario_id=cenario["a"].id, nome="Itaú")
    db.add(outra)
    db.flush()
    db.add(_lanc(cenario, conta_id=outra.id))
    db.commit()


@pytest.mark.parametrize("ano_mes", ["2026-13", "2026-00", "2026/10", "26-10", "2026-1"])
def test_ano_mes_invalido_recusado(db: Session, cenario, ano_mes):
    db.add(Mes(usuario_id=cenario["a"].id, ano_mes=ano_mes))
    with pytest.raises(IntegrityError):
        db.commit()


def test_mes_unico_por_pessoa(db: Session, cenario):
    db.add(Mes(usuario_id=cenario["b"].id, ano_mes="2026-10"))  # outra pessoa: ok
    db.commit()
    db.add(Mes(usuario_id=cenario["a"].id, ano_mes="2026-10"))
    with pytest.raises(IntegrityError):
        db.commit()


def test_regra_padrao_nao_tem_usuario(db: Session, cenario):
    db.add(
        RegraCategoria(
            lar_id=cenario["lar"].id,
            usuario_id=cenario["a"].id,
            padrao="aluguel",
            modo=ModoRegra.CONTEM,
            tipo=TipoLancamento.SAIDA,
            categoria_id=cenario["cat"].id,
            origem=OrigemRegra.PADRAO,
        )
    )
    with pytest.raises(IntegrityError):
        db.commit()


def test_enum_invalido_recusado(db: Session, cenario):
    db.add(_lanc(cenario, tipo="transferencia"))
    with pytest.raises(StatementError):
        db.commit()
