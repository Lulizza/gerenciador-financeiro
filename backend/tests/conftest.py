from collections.abc import Callable, Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.config import Settings
from app.main import create_app
from app.models import Base, Usuario
from app.seguranca.senha import gerar_hash

ORIGEM = "https://testserver"
CABECALHOS = {"Origin": ORIGEM, "X-Fluxo": "1"}
SENHA = "senha-de-teste-123"


@pytest.fixture
def cfg() -> Settings:
    return Settings(
        _env_file=None,
        ambiente="teste",
        database_url="sqlite://",
        origens_permitidas=[ORIGEM],
    )


@pytest.fixture
def app(cfg: Settings) -> Iterator[FastAPI]:
    a = create_app(cfg)
    Base.metadata.create_all(a.state.engine)
    yield a
    a.state.engine.dispose()


@pytest.fixture
def db(app: FastAPI) -> Iterator[Session]:
    with app.state.sessionmaker() as s:
        yield s


@pytest.fixture
def novo_cliente(app: FastAPI) -> Callable[..., TestClient]:
    """Cada cliente tem seus próprios cookies, como um navegador diferente."""

    def _criar(**kw) -> TestClient:
        kw.setdefault("headers", CABECALHOS)
        return TestClient(app, base_url=ORIGEM, raise_server_exceptions=False, **kw)

    return _criar


@pytest.fixture
def cliente(novo_cliente) -> TestClient:
    return novo_cliente()


def criar_usuario(db: Session, lar_id: int, email: str, senha: str = SENHA) -> Usuario:
    u = Usuario(lar_id=lar_id, nome=email.split("@")[0], email=email, senha_hash=gerar_hash(senha))
    db.add(u)
    db.commit()
    return u


def logar(cliente: TestClient, email: str, senha: str = SENHA) -> TestClient:
    r = cliente.post("/api/auth/login", json={"email": email, "senha": senha})
    assert r.status_code == 200, r.text
    return cliente
