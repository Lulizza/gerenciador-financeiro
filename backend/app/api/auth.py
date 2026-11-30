from fastapi import APIRouter, HTTPException, Request, Response
from sqlalchemy import select

from app.api.deps import Cfg, Db, UsuarioAtual
from app.models import Usuario, agora
from app.schemas.auth import LoginEntrada, UsuarioSaida
from app.seguranca.senha import gerar_hash, normalizar_email, precisa_rehash, verificar_senha
from app.seguranca.sessao import (
    NOME_COOKIE,
    apagar_cookie,
    criar_sessao,
    definir_cookie,
    encerrar_sessao,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])

_CREDENCIAIS_INVALIDAS = "E-mail ou senha incorretos."


@router.post("/login", response_model=UsuarioSaida)
def login(dados: LoginEntrada, request: Request, response: Response, db: Db, cfg: Cfg) -> Usuario:
    limitador = request.app.state.limitador
    email = normalizar_email(dados.email)
    ip = request.client.host if request.client else "desconhecido"
    chaves = (f"ip:{ip}", f"email:{email}")

    espera = limitador.espera(*chaves)
    if espera:
        raise HTTPException(
            429,
            "Muitas tentativas. Tente de novo em alguns minutos.",
            headers={"Retry-After": str(espera)},
        )

    usuario = db.scalar(select(Usuario).where(Usuario.email == email))
    if usuario is None or not verificar_senha(usuario.senha_hash, dados.senha):
        if usuario is None:
            verificar_senha(None, dados.senha)  # mesmo tempo de resposta
        limitador.registrar_falha(*chaves)
        raise HTTPException(401, _CREDENCIAIS_INVALIDAS)

    limitador.limpar(*chaves)
    if precisa_rehash(usuario.senha_hash):
        usuario.senha_hash = gerar_hash(dados.senha)
    token = criar_sessao(db, usuario, cfg, agora())
    db.commit()
    definir_cookie(response, token, cfg)
    return usuario


@router.post("/logout", status_code=204)
def logout(request: Request, db: Db, cfg: Cfg) -> Response:
    token = request.cookies.get(NOME_COOKIE)
    if token:
        encerrar_sessao(db, token)
    resposta = Response(status_code=204)
    apagar_cookie(resposta, cfg)
    return resposta


@router.get("/me", response_model=UsuarioSaida)
def me(usuario: UsuarioAtual) -> Usuario:
    return usuario
