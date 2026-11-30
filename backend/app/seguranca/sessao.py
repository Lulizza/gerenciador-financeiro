"""Sessões guardadas no servidor. O cliente só tem um token aleatório no cookie."""

import hashlib
import secrets
from datetime import datetime, timedelta

from fastapi import Response
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import Sessao, Usuario

NOME_COOKIE = "fluxo_sessao"

# Evita uma escrita no banco a cada requisição.
_INTERVALO_TOQUE = timedelta(minutes=5)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def criar_sessao(db: Session, usuario: Usuario, cfg: Settings, agora: datetime) -> str:
    token = secrets.token_urlsafe(32)
    db.add(
        Sessao(
            usuario_id=usuario.id,
            token_hash=hash_token(token),
            criado_em=agora,
            ultimo_uso_em=agora,
            expira_em=agora + timedelta(days=cfg.sessao_maxima_dias),
        )
    )
    return token


def validar_sessao(db: Session, token: str, cfg: Settings, agora: datetime) -> Sessao | None:
    """Retorna a sessão válida ou None. Sessões vencidas são apagadas."""
    sessao = db.scalar(select(Sessao).where(Sessao.token_hash == hash_token(token)))
    if sessao is None:
        return None

    inativa = agora - sessao.ultimo_uso_em >= timedelta(hours=cfg.sessao_inatividade_horas)
    if agora >= sessao.expira_em or inativa:
        db.delete(sessao)
        db.commit()
        return None

    if agora - sessao.ultimo_uso_em >= _INTERVALO_TOQUE:
        sessao.ultimo_uso_em = agora
        db.commit()
    return sessao


def encerrar_sessao(db: Session, token: str) -> None:
    db.execute(delete(Sessao).where(Sessao.token_hash == hash_token(token)))
    db.commit()


def encerrar_todas(db: Session, usuario_id: int) -> None:
    db.execute(delete(Sessao).where(Sessao.usuario_id == usuario_id))


def definir_cookie(response: Response, token: str, cfg: Settings) -> None:
    response.set_cookie(
        NOME_COOKIE,
        token,
        max_age=cfg.sessao_maxima_dias * 24 * 3600,
        httponly=True,
        secure=cfg.cookie_secure,
        # Lax (e não Strict): o Web Share Target chega como navegação vinda do
        # sistema, e Strict deixaria a pessoa deslogada nesse caso.
        samesite="lax",
        path="/",
    )


def apagar_cookie(response: Response, cfg: Settings) -> None:
    response.delete_cookie(
        NOME_COOKIE, path="/", httponly=True, secure=cfg.cookie_secure, samesite="lax"
    )
