"""Criação do app. Rodar com: uvicorn --factory app.main:create_app"""

from pathlib import Path

from fastapi import FastAPI
from sqlalchemy.orm import sessionmaker

from app.api import auth, cadastros, importacoes, lancamentos, resumo, saude
from app.config import Settings, get_settings
from app.db import criar_engine
from app.errors import registrar_handlers
from app.logs import Observabilidade, configurar_logging
from app.seguranca.csrf import ProtecaoCSRF
from app.seguranca.rate_limit import LimitadorTentativas
from app.telas import montar_telas


def create_app(cfg: Settings | None = None) -> FastAPI:
    cfg = cfg or get_settings()
    configurar_logging()

    dev = cfg.ambiente == "dev"
    app = FastAPI(
        title="Fluxo",
        debug=False,
        docs_url="/docs" if dev else None,
        redoc_url=None,
        openapi_url="/openapi.json" if dev else None,
    )

    engine = criar_engine(cfg.database_url)
    app.state.settings = cfg
    app.state.engine = engine
    app.state.sessionmaker = sessionmaker(engine, expire_on_commit=False)
    app.state.limitador = LimitadorTentativas(cfg.login_max_falhas, cfg.login_janela_segundos)

    registrar_handlers(app)
    # O último adicionado é o mais externo: Observabilidade registra até os 403 do CSRF.
    app.add_middleware(ProtecaoCSRF, origens=set(cfg.origens_permitidas))
    app.add_middleware(Observabilidade)

    app.include_router(saude.router)
    app.include_router(auth.router)
    app.include_router(cadastros.router)
    app.include_router(importacoes.router)
    app.include_router(lancamentos.router)
    app.include_router(resumo.router)
    # Por último: a rota das telas pega todo GET que não é da API.
    if cfg.pasta_telas:
        montar_telas(app, Path(cfg.pasta_telas))
    return app
