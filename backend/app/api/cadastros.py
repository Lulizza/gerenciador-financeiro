from collections.abc import Sequence

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.api.deps import Db, UsuarioAtual
from app.models import Categoria, Conta
from app.schemas.cadastros import CategoriaSaida, ContaSaida

router = APIRouter(prefix="/api", tags=["cadastros"])


@router.get("/contas", response_model=list[ContaSaida])
def listar_contas(usuario: UsuarioAtual, db: Db) -> Sequence[Conta]:
    return db.scalars(
        select(Conta).where(Conta.usuario_id == usuario.id).order_by(Conta.nome)
    ).all()


@router.get("/contas/{conta_id}", response_model=ContaSaida)
def obter_conta(conta_id: int, usuario: UsuarioAtual, db: Db) -> Conta:
    conta = db.scalar(select(Conta).where(Conta.id == conta_id, Conta.usuario_id == usuario.id))
    if conta is None:
        raise HTTPException(404, "Conta não encontrada.")
    return conta


@router.get("/categorias", response_model=list[CategoriaSaida])
def listar_categorias(usuario: UsuarioAtual, db: Db) -> Sequence[Categoria]:
    return db.scalars(
        select(Categoria)
        .where(Categoria.lar_id == usuario.lar_id)
        .order_by(Categoria.tipo, Categoria.id)
    ).all()
