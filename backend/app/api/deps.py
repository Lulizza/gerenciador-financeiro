"""Dependências comuns das rotas.

Toda rota com dados usa UsuarioAtual e filtra as consultas por usuario.id
(dados da pessoa) ou usuario.lar_id (categorias e regras padrão). Um id de outra
pessoa responde 404, para não confirmar que ele existe.
"""

from typing import Annotated

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.config import Settings
from app.db import get_db
from app.models import Usuario, agora
from app.seguranca.sessao import NOME_COOKIE, validar_sessao


def get_cfg(request: Request) -> Settings:
    return request.app.state.settings


Db = Annotated[Session, Depends(get_db)]
Cfg = Annotated[Settings, Depends(get_cfg)]


def usuario_atual(request: Request, db: Db, cfg: Cfg) -> Usuario:
    token = request.cookies.get(NOME_COOKIE)
    sessao = validar_sessao(db, token, cfg, agora()) if token else None
    if sessao is None:
        raise HTTPException(401, "Faça login para continuar.")
    return sessao.usuario


UsuarioAtual = Annotated[Usuario, Depends(usuario_atual)]
