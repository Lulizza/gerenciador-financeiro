"""Proteção contra CSRF para a sessão em cookie.

Toda requisição à API que altera dados precisa:
- vir de uma origem permitida (cabeçalho Origin); e
- trazer o cabeçalho X-Fluxo: 1. Um cabeçalho personalizado obriga o navegador
  a fazer preflight, que outro site não consegue passar (não há CORS liberado).
"""

from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

METODOS_SEGUROS = {"GET", "HEAD", "OPTIONS"}


class ProtecaoCSRF:
    def __init__(self, app: ASGIApp, origens: set[str]) -> None:
        self.app = app
        self.origens = origens

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if (
            scope["type"] == "http"
            and scope["method"] not in METODOS_SEGUROS
            and scope["path"].startswith("/api/")
        ):
            headers = Headers(scope=scope)
            if headers.get("x-fluxo") != "1" or headers.get("origin") not in self.origens:
                resposta = JSONResponse({"erro": "Requisição recusada."}, status_code=403)
                await resposta(scope, receive, send)
                return
        await self.app(scope, receive, send)
