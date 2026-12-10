"""Serve as telas compiladas (frontend/dist) na mesma origem da API.

Assim o navegador e o app Android falam com um endereço só: cookie de sessão e
proteção CSRF funcionam sem CORS.

- /assets/*: arquivos com hash no nome; cache de um ano.
- Arquivos da raiz do dist (ícone, manifest): servidos como estão.
- Qualquer outro caminho fora de /api: index.html, sem cache, para o app abrir
  na versão mais nova depois de um deploy.
"""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

# Estilos inline: o React usa o atributo style (barras, cores das categorias).
CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; font-src 'self'; connect-src 'self'; "
    "frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'"
)
_CABECALHOS_HTML = {"Cache-Control": "no-cache", "Content-Security-Policy": CSP}


class _Assets(StaticFiles):
    async def get_response(self, path, scope):  # type: ignore[no-untyped-def]
        resp = await super().get_response(path, scope)
        if resp.status_code == 200:
            resp.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return resp


def montar_telas(app: FastAPI, pasta: Path) -> None:
    pasta = pasta.resolve()
    indice = pasta / "index.html"
    if not indice.is_file():
        raise RuntimeError(f"index.html não encontrado em {pasta}; rode npm run build")

    if (pasta / "assets").is_dir():
        app.mount("/assets", _Assets(directory=pasta / "assets"), name="assets")

    @app.get("/{caminho:path}", include_in_schema=False)
    def tela(caminho: str) -> FileResponse:
        if caminho == "api" or caminho.startswith("api/"):
            raise HTTPException(404)
        arquivo = (pasta / caminho).resolve()
        dentro = arquivo.is_relative_to(pasta) and arquivo != pasta
        if caminho and dentro and arquivo.is_file() and arquivo.name != "index.html":
            return FileResponse(arquivo, headers={"Cache-Control": "public, max-age=3600"})
        return FileResponse(indice, headers=_CABECALHOS_HTML)
