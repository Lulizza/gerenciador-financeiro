from datetime import timedelta

import pytest
from sqlalchemy import select

from app.models import Sessao, agora
from app.seed import criar_lar
from app.seguranca.sessao import NOME_COOKIE
from tests.conftest import SENHA, criar_usuario, logar

EMAIL = "luiza@exemplo.com"


@pytest.fixture
def usuaria(db):
    lar = criar_lar(db, "Casa")
    db.commit()
    return criar_usuario(db, lar.id, EMAIL)


def _login(cliente, email=EMAIL, senha=SENHA):
    return cliente.post("/api/auth/login", json={"email": email, "senha": senha})


def test_login_cria_cookie_seguro(cliente, usuaria):
    r = _login(cliente)
    assert r.status_code == 200
    assert r.json() == {
        "id": usuaria.id,
        "nome": "luiza",
        "email": EMAIL,
        "lar": {"id": usuaria.lar_id, "nome": "Casa"},
    }
    cookie = r.headers["set-cookie"]
    assert cookie.startswith(f"{NOME_COOKIE}=")
    for flag in ("HttpOnly", "Secure", "SameSite=lax", "Path=/"):
        assert flag in cookie


def test_me_exige_login(cliente, usuaria):
    r = cliente.get("/api/auth/me")
    assert r.status_code == 401
    assert r.json() == {"erro": "Faça login para continuar."}

    logar(cliente, EMAIL)
    assert cliente.get("/api/auth/me").json()["email"] == EMAIL


def test_email_ignora_maiusculas_e_espacos(cliente, usuaria):
    assert _login(cliente, email="  Luiza@Exemplo.COM ").status_code == 200


def test_senha_errada_e_email_inexistente_dao_a_mesma_resposta(cliente, usuaria):
    errada = _login(cliente, senha="errada")
    inexistente = _login(cliente, email="ninguem@exemplo.com")
    assert errada.status_code == inexistente.status_code == 401
    assert errada.json() == inexistente.json() == {"erro": "E-mail ou senha incorretos."}
    assert "set-cookie" not in errada.headers


def test_bloqueia_depois_de_5_falhas_mesmo_com_a_senha_certa(cliente, usuaria):
    for _ in range(5):
        assert _login(cliente, senha="errada").status_code == 401
    r = _login(cliente)
    assert r.status_code == 429
    assert int(r.headers["Retry-After"]) > 0
    assert r.json()["erro"].startswith("Muitas tentativas")


def test_login_certo_zera_as_falhas(cliente, usuaria):
    for _ in range(4):
        _login(cliente, senha="errada")
    assert _login(cliente).status_code == 200
    for _ in range(4):
        assert _login(cliente, senha="errada").status_code == 401
    assert _login(cliente).status_code == 200


def test_logout_invalida_a_sessao(novo_cliente, usuaria):
    c = logar(novo_cliente(), EMAIL)
    token = c.cookies.get(NOME_COOKIE)

    r = c.post("/api/auth/logout")
    assert r.status_code == 204
    assert c.get("/api/auth/me").status_code == 401

    # Mesmo guardando o token antigo, ele não vale mais.
    roubado = novo_cliente(cookies={NOME_COOKIE: token})
    assert roubado.get("/api/auth/me").status_code == 401


def test_logout_sem_sessao_nao_quebra(cliente):
    assert cliente.post("/api/auth/logout").status_code == 204


def test_sessao_inativa_expira(cliente, usuaria, db):
    logar(cliente, EMAIL)
    sessao = db.scalar(select(Sessao))
    sessao.ultimo_uso_em = agora() - timedelta(days=15)
    db.commit()
    assert cliente.get("/api/auth/me").status_code == 401


def test_token_inventado(novo_cliente, usuaria):
    c = novo_cliente(cookies={NOME_COOKIE: "inventado"})
    assert c.get("/api/auth/me").status_code == 401
