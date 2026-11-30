"""Envio de extrato.

Fluxo no app: envia o arquivo sem `modo`. Se a conta já tem lançamentos em algum
dos meses do extrato, a resposta é 409 com esses meses; o app pergunta à pessoa e
envia de novo com modo=substituir ou modo=mesclar.
"""

from pathlib import PurePath
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.deps import Db, UsuarioAtual
from app.importacao.leitor import ler_extrato
from app.importacao.servico import MesesJaImportados, ModoImportacao, importar
from app.importacao.tipos import ArquivoInvalido
from app.models import Conta
from app.schemas.importacao import ImportacaoSaida, MesImportadoSaida

router = APIRouter(prefix="/api", tags=["importacoes"])

TAMANHO_MAXIMO = 5 * 1024 * 1024  # 5 MB: um extrato de um mês tem bem menos


def _nome_arquivo(nome: str | None) -> str:
    # Só o nome, sem pastas (navegadores antigos mandam o caminho inteiro).
    return PurePath((nome or "").replace("\\", "/")).name[:255] or "extrato"


@router.post(
    "/importacoes",
    status_code=201,
    response_model=ImportacaoSaida,
    responses={409: {"description": "Conta já tem lançamentos nesses meses"}},
)
def enviar_extrato(
    usuario: UsuarioAtual,
    db: Db,
    arquivo: Annotated[UploadFile, File()],
    conta_id: Annotated[int, Form()],
    modo: Annotated[ModoImportacao | None, Form()] = None,
):
    conta = db.scalar(select(Conta).where(Conta.id == conta_id, Conta.usuario_id == usuario.id))
    if conta is None:
        raise HTTPException(404, "Conta não encontrada.")

    conteudo = arquivo.file.read(TAMANHO_MAXIMO + 1)
    if len(conteudo) > TAMANHO_MAXIMO:
        raise HTTPException(413, "Arquivo grande demais. O limite é 5 MB.")

    try:
        formato, lidos = ler_extrato(conteudo)
        resultado = importar(
            db, usuario, conta, _nome_arquivo(arquivo.filename), formato, lidos, modo
        )
        db.commit()
    except ArquivoInvalido as exc:
        db.rollback()
        raise HTTPException(422, str(exc)) from exc
    except MesesJaImportados as exc:
        db.rollback()
        return JSONResponse(
            {
                "erro": "Essa conta já tem lançamentos nesse período. Substituir ou mesclar?",
                "meses_existentes": exc.meses,
            },
            status_code=409,
        )
    except IntegrityError as exc:
        # Duas importações da mesma conta ao mesmo tempo.
        db.rollback()
        raise HTTPException(409, "Outra importação estava em andamento. Tente de novo.") from exc

    imp = resultado.importacao
    return ImportacaoSaida(
        id=imp.id,
        conta_id=imp.conta_id,
        formato=imp.formato,
        qtd_lidos=imp.qtd_lidos,
        qtd_inseridos=imp.qtd_inseridos,
        qtd_ignorados=resultado.qtd_ignorados,
        inicio=resultado.inicio,
        fim=resultado.fim,
        meses=[MesImportadoSaida(**vars(m)) for m in resultado.meses],
    )
