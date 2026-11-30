"""Ninguém acessa dados de outra pessoa pelo id.

Cenário: Ana e Bia no mesmo lar; Caio em outro lar.
"""

import pytest

from app.models import Conta
from app.seed import criar_lar
from tests.conftest import criar_usuario, logar


@pytest.fixture
def pessoas(db, novo_cliente):
    casa = criar_lar(db, "Casa")
    outro = criar_lar(db, "Outro lar")
    db.commit()
    ana = criar_usuario(db, casa.id, "ana@ex.com")
    criar_usuario(db, casa.id, "bia@ex.com")
    criar_usuario(db, outro.id, "caio@ex.com")

    conta_ana = Conta(usuario_id=ana.id, nome="Nubank")
    db.add(conta_ana)
    db.commit()

    return {
        "conta_ana": conta_ana,
        "ana": logar(novo_cliente(), "ana@ex.com"),
        "bia": logar(novo_cliente(), "bia@ex.com"),
        "caio": logar(novo_cliente(), "caio@ex.com"),
    }


def test_dona_ve_a_propria_conta(pessoas):
    cid = pessoas["conta_ana"].id
    assert pessoas["ana"].get(f"/api/contas/{cid}").json() == {"id": cid, "nome": "Nubank"}
    assert [c["nome"] for c in pessoas["ana"].get("/api/contas").json()] == ["Nubank"]


@pytest.mark.parametrize("quem", ["bia", "caio"])
def test_outra_pessoa_recebe_404_e_lista_vazia(pessoas, quem):
    cid = pessoas["conta_ana"].id
    r = pessoas[quem].get(f"/api/contas/{cid}")
    assert r.status_code == 404
    assert r.json() == {"erro": "Conta não encontrada."}
    assert pessoas[quem].get("/api/contas").json() == []


def test_categorias_sao_compartilhadas_so_dentro_do_lar(pessoas):
    ana = pessoas["ana"].get("/api/categorias").json()
    bia = pessoas["bia"].get("/api/categorias").json()
    caio = pessoas["caio"].get("/api/categorias").json()

    assert ana == bia
    assert len(ana) == len(caio) > 0
    assert {c["id"] for c in ana}.isdisjoint({c["id"] for c in caio})


def test_sem_login_nada_e_visivel(novo_cliente, pessoas):
    c = novo_cliente()
    for url in ("/api/contas", f"/api/contas/{pessoas['conta_ana'].id}", "/api/categorias"):
        assert c.get(url).status_code == 401
