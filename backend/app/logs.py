"""Logs e cabeçalhos de cada requisição.

Os logs registram só método, caminho, status, duração e um id da requisição.
Nunca o corpo, a query string, descrições ou valores de lançamentos.
"""

import logging
import time
import uuid

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

log = logging.getLogger("fluxo")

CABECALHOS_SEGURANCA = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "same-origin",
}


def configurar_logging(nivel: int = logging.INFO) -> None:
    logging.basicConfig(level=nivel, format="%(asctime)s %(levelname)s %(name)s %(message)s")


class Observabilidade:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        rid = uuid.uuid4().hex[:12]
        scope.setdefault("state", {})["request_id"] = rid
        eh_api = scope["path"].startswith("/api/")
        inicio = time.perf_counter()
        status = 500

        async def _send(msg: Message) -> None:
            nonlocal status
            if msg["type"] == "http.response.start":
                status = msg["status"]
                headers = MutableHeaders(scope=msg)
                headers["X-Request-ID"] = rid
                for nome, valor in CABECALHOS_SEGURANCA.items():
                    headers.setdefault(nome, valor)
                if eh_api:
                    # Respostas da API têm dados bancários: nada de cache.
                    headers["Cache-Control"] = "no-store"
            await send(msg)

        try:
            await self.app(scope, receive, _send)
        finally:
            ms = (time.perf_counter() - inicio) * 1000
            log.info("%s %s %s %.0fms id=%s", scope["method"], scope["path"], status, ms, rid)
