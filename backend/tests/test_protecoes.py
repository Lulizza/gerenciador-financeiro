"""CSRF, respostas de erro e cabeçalhos."""

import logging

import pytest
from fastapi import FastAPI

from app.config import Settings
from app.main import create_app

SEGREDO = "segredo-que-nao-pode-vazar"


# --- CSRF ---


@pytest.mark.parametrize(
    "cabecalhos",
    [
        {},
        {"Origin": "https://testserver"},  # sem X-Fluxo
        {"X-Fluxo": "1"},  # sem Origin
        {"Origin": "https://site-malicioso.com", "X-Fluxo": "1"},
        {"Origin": "https://testserver", "X-Fluxo": "0"},
    ],
)
def test_post_sem_protecao_csrf_e_recusado(novo_cliente, cabecalhos):
    c = novo_cliente(headers=cabecalhos)
    r = c.post("/api/auth/login", json={"email": "a@b.com", "senha": "x"})
    assert r.status_code == 403
    assert r.json() == {"erro": "Requisição recusada."}


def test_get_nao_precisa_de_cabecalho(novo_cliente):
    assert novo_cliente(headers={}).get("/api/saude").json() == {"status": "ok"}


# --- erros ---


def test_404_em_portugues(cliente):
    r = cliente.get("/api/nao-existe")
    assert r.status_code == 404
    assert r.json() == {"erro": "Não encontrado."}


def test_validacao_nao_ecoa_o_que_foi_enviado(cliente):
    r = cliente.post("/api/auth/login", json={"senha": SEGREDO})
    assert r.status_code == 422
    assert r.json() == {"erro": "Dados inválidos.", "campos": ["email"]}
    assert SEGREDO not in r.text


@pytest.fixture
def app_com_falha(cfg: Settings) -> FastAPI:
    app = create_app(cfg)

    @app.get("/api/falha")
    def _falha():
        raise RuntimeError(f"detalhe interno {SEGREDO}")

    return app


def test_erro_interno_nao_vaza_stack_trace(app_com_falha, caplog):
    from fastapi.testclient import TestClient

    c = TestClient(app_com_falha, base_url="https://testserver", raise_server_exceptions=False)
    with caplog.at_level(logging.ERROR, logger="fluxo"):
        r = c.get("/api/falha")

    assert r.status_code == 500
    corpo = r.json()
    assert corpo["erro"] == "Erro interno. Tente de novo."
    assert SEGREDO not in r.text
    assert "Traceback" not in r.text
    # O id da resposta aparece no log, para achar o erro no servidor.
    assert any(corpo["id"] in m for m in caplog.messages)


# --- cabeçalhos ---


def test_cabecalhos_de_seguranca_e_sem_cache(cliente):
    r = cliente.get("/api/saude")
    assert r.headers["Cache-Control"] == "no-store"
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"
    assert len(r.headers["X-Request-ID"]) == 12


def test_log_de_requisicao_nao_tem_corpo(cliente, caplog):
    with caplog.at_level(logging.INFO, logger="fluxo"):
        cliente.post("/api/auth/login", json={"email": "a@b.com", "senha": SEGREDO})
    assert any("POST /api/auth/login 401" in m for m in caplog.messages)
    assert all(SEGREDO not in m and "a@b.com" not in m for m in caplog.messages)


def test_docs_so_em_dev(novo_cliente):
    # ambiente "teste" nas fixtures: sem /docs.
    assert novo_cliente().get("/docs").status_code == 404
