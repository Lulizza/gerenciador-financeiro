"""Telas servidas pela API (produção) e backup do banco."""

import sqlite3
from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.backup import caminho_sqlite, fazer_backup
from app.config import Settings
from app.main import create_app
from app.models import Base
from tests.conftest import ORIGEM


@pytest.fixture
def telas(tmp_path: Path) -> Path:
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<!doctype html><title>Fluxo</title>")
    (dist / "assets" / "index-abc123.js").write_text("console.log(1)")
    (dist / "icone.svg").write_text("<svg/>")
    (tmp_path / "segredo.txt").write_text("não pode sair")
    return dist


@pytest.fixture
def cliente_prod(telas: Path):
    cfg = Settings(
        _env_file=None,
        ambiente="prod",
        database_url="sqlite://",
        origens_permitidas=[ORIGEM],
        pasta_telas=str(telas),
    )
    app = create_app(cfg)
    Base.metadata.create_all(app.state.engine)
    with TestClient(app, base_url=ORIGEM) as c:
        yield c


def test_raiz_e_rotas_do_app_devolvem_index(cliente_prod):
    for caminho in ("/", "/meses/2026-10", "/qualquer/coisa"):
        r = cliente_prod.get(caminho)
        assert r.status_code == 200
        assert "<title>Fluxo</title>" in r.text
        assert r.headers["cache-control"] == "no-cache"
        assert "frame-ancestors 'none'" in r.headers["content-security-policy"]


def test_assets_com_cache_longo(cliente_prod):
    r = cliente_prod.get("/assets/index-abc123.js")
    assert r.status_code == 200
    assert "immutable" in r.headers["cache-control"]
    assert cliente_prod.get("/assets/nao-existe.js").status_code == 404


def test_arquivo_da_raiz(cliente_prod):
    r = cliente_prod.get("/icone.svg")
    assert r.text == "<svg/>"


@pytest.mark.parametrize("caminho", ["/../segredo.txt", "/%2e%2e/segredo.txt", "/..%2fsegredo.txt"])
def test_nao_sai_da_pasta_das_telas(cliente_prod, caminho):
    r = cliente_prod.get(caminho)
    assert "não pode sair" not in r.text


def test_api_continua_respondendo_json(cliente_prod):
    assert cliente_prod.get("/api/saude").json() == {"status": "ok"}
    r = cliente_prod.get("/api/nao-existe")
    assert r.status_code == 404
    assert r.json() == {"erro": "Não encontrado."}
    assert cliente_prod.get("/api/meses").status_code == 401


def test_sem_pasta_de_telas_so_a_api(cliente):
    assert cliente.get("/").status_code == 404


def test_pasta_sem_index_falha_ao_subir(tmp_path):
    cfg = Settings(_env_file=None, database_url="sqlite://", pasta_telas=str(tmp_path))
    with pytest.raises(RuntimeError, match="index.html"):
        create_app(cfg)


# --- backup ---


def test_backup_copia_o_banco_e_apaga_os_antigos(tmp_path):
    banco = tmp_path / "fluxo.db"
    with sqlite3.connect(banco) as c:
        c.execute("CREATE TABLE t (x)")
        c.execute("INSERT INTO t VALUES (42)")
    destino = tmp_path / "backups"
    destino.mkdir()
    (destino / "fluxo-2026-01-01.db").write_text("velho")
    (destino / "fluxo-2026-11-20.db").write_text("recente")
    (destino / "outro-arquivo.db").write_text("não mexer")

    arquivo = fazer_backup(banco, destino, 30, datetime(2026, 11, 30, 3, tzinfo=UTC))

    assert arquivo.name == "fluxo-2026-11-30.db"
    with sqlite3.connect(arquivo) as c:
        assert c.execute("SELECT x FROM t").fetchone() == (42,)
    assert sorted(p.name for p in destino.iterdir()) == [
        "fluxo-2026-11-20.db",
        "fluxo-2026-11-30.db",
        "outro-arquivo.db",
    ]


@pytest.mark.parametrize("url", ["sqlite://", "sqlite:///:memory:", "postgresql://x/y"])
def test_backup_so_para_sqlite_em_arquivo(url):
    with pytest.raises(ValueError):
        caminho_sqlite(url)


def test_caminho_do_sqlite():
    assert caminho_sqlite("sqlite:////dados/fluxo.db") == Path("/dados/fluxo.db")
