"""Respostas de erro no formato {"erro": "..."}, sem stack trace e sem ecoar dados."""

import logging
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

log = logging.getLogger("fluxo")

_MENSAGENS = {
    400: "Requisição inválida.",
    401: "Faça login para continuar.",
    403: "Requisição recusada.",
    404: "Não encontrado.",
    405: "Método não permitido.",
    413: "Arquivo grande demais.",
    429: "Muitas tentativas. Tente de novo em alguns minutos.",
}


def registrar_handlers(app: FastAPI) -> None:
    @app.exception_handler(StarletteHTTPException)
    async def _http(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
        detalhe = exc.detail
        # Mensagens padrão do Starlette ("Not Found") viram português.
        if not isinstance(detalhe, str) or detalhe == HTTPStatus(exc.status_code).phrase:
            detalhe = _MENSAGENS.get(exc.status_code, "Não foi possível concluir a requisição.")
        return JSONResponse({"erro": detalhe}, status_code=exc.status_code, headers=exc.headers)

    @app.exception_handler(RequestValidationError)
    async def _validacao(_request: Request, exc: RequestValidationError) -> JSONResponse:
        # Só os nomes dos campos: o padrão do FastAPI ecoa o valor enviado,
        # o que devolveria senhas e dados do extrato na resposta.
        campos = sorted(
            {".".join(str(p) for p in e["loc"][1:]) or str(e["loc"][0]) for e in exc.errors()}
        )
        return JSONResponse({"erro": "Dados inválidos.", "campos": campos}, status_code=422)

    @app.exception_handler(Exception)
    async def _interno(request: Request, exc: Exception) -> JSONResponse:
        rid = getattr(request.state, "request_id", "-")
        log.error("erro interno id=%s tipo=%s", rid, type(exc).__name__, exc_info=exc)
        return JSONResponse({"erro": "Erro interno. Tente de novo.", "id": rid}, status_code=500)
