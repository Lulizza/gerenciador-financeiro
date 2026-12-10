"""Correção de categoria e regras da pessoa.

Corrigir a categoria de um lançamento marca a escolha como manual (reaplicar regras
não mexe nela) e, por padrão, cria ou atualiza uma regra só de quem corrigiu.
"""

from collections.abc import Sequence

from fastapi import APIRouter, HTTPException, Response
from sqlalchemy import select

from app.api.deps import Db, UsuarioAtual
from app.categorizacao import chave_descricao
from app.dinheiro import centavos_para_decimal
from app.models import Categoria, Lancamento, ModoRegra, OrigemRegra, RegraCategoria, Usuario
from app.schemas.lancamentos import CorrecaoEntrada, CorrecaoSaida, LancamentoSaida, RegraSaida

router = APIRouter(prefix="/api", tags=["lancamentos"])


def lancamento_saida(lanc: Lancamento) -> LancamentoSaida:
    return LancamentoSaida(
        id=lanc.id,
        conta_id=lanc.conta_id,
        data=lanc.data,
        descricao=lanc.descricao,
        valor=centavos_para_decimal(lanc.valor_centavos),
        tipo=lanc.tipo,
        categoria_id=lanc.categoria_id,
        categoria_manual=lanc.categoria_manual,
    )


def _lembrar(db: Db, usuario: Usuario, lanc: Lancamento, chave: str) -> int:
    """Cria ou atualiza a regra e aplica aos lançamentos iguais. Devolve quantos mudaram."""
    regra = db.scalar(
        select(RegraCategoria).where(
            RegraCategoria.lar_id == usuario.lar_id,
            RegraCategoria.usuario_id == usuario.id,
            RegraCategoria.tipo == lanc.tipo,
            RegraCategoria.modo == ModoRegra.IGUAL,
            RegraCategoria.padrao == chave,
        )
    )
    if regra is None:
        db.add(
            RegraCategoria(
                lar_id=usuario.lar_id,
                usuario_id=usuario.id,
                padrao=chave,
                modo=ModoRegra.IGUAL,
                tipo=lanc.tipo,
                categoria_id=lanc.categoria_id,
                origem=OrigemRegra.USUARIO,
            )
        )
    else:
        regra.categoria_id = lanc.categoria_id

    outros = db.execute(
        select(Lancamento.id, Lancamento.descricao_norm).where(
            Lancamento.usuario_id == usuario.id,
            Lancamento.tipo == lanc.tipo,
            Lancamento.categoria_manual.is_(False),
            Lancamento.categoria_id != lanc.categoria_id,
            Lancamento.id != lanc.id,
        )
    )
    ids = [lid for lid, norm in outros if chave_descricao(norm) == chave]
    for outro in db.scalars(select(Lancamento).where(Lancamento.id.in_(ids))):
        outro.categoria_id = lanc.categoria_id
    return len(ids)


@router.patch("/lancamentos/{lancamento_id}", response_model=CorrecaoSaida)
def corrigir_categoria(
    lancamento_id: int, dados: CorrecaoEntrada, usuario: UsuarioAtual, db: Db
) -> CorrecaoSaida:
    lanc = db.scalar(
        select(Lancamento).where(
            Lancamento.id == lancamento_id, Lancamento.usuario_id == usuario.id
        )
    )
    if lanc is None:
        raise HTTPException(404, "Lançamento não encontrado.")
    categoria = db.scalar(
        select(Categoria).where(
            Categoria.id == dados.categoria_id, Categoria.lar_id == usuario.lar_id
        )
    )
    if categoria is None:
        raise HTTPException(404, "Categoria não encontrada.")
    if categoria.tipo != lanc.tipo:
        tipo = "entrada" if lanc.tipo == "entrada" else "saída"
        raise HTTPException(422, f"Escolha uma categoria de {tipo}.")

    lanc.categoria_id = categoria.id
    lanc.categoria_manual = True
    atualizados = 0
    if dados.criar_regra and (chave := chave_descricao(lanc.descricao_norm)):
        atualizados = _lembrar(db, usuario, lanc, chave)
    db.commit()
    return CorrecaoSaida(lancamento=lancamento_saida(lanc), qtd_outros_atualizados=atualizados)


@router.get("/regras", response_model=list[RegraSaida])
def listar_regras(usuario: UsuarioAtual, db: Db) -> Sequence[RegraCategoria]:
    """Só as regras criadas pela pessoa; as padrão do lar não aparecem."""
    return db.scalars(
        select(RegraCategoria)
        .where(RegraCategoria.lar_id == usuario.lar_id, RegraCategoria.usuario_id == usuario.id)
        .order_by(RegraCategoria.padrao)
    ).all()


@router.delete("/regras/{regra_id}", status_code=204)
def apagar_regra(regra_id: int, usuario: UsuarioAtual, db: Db) -> Response:
    """Os lançamentos já categorizados por ela continuam como estão."""
    regra = db.scalar(
        select(RegraCategoria).where(
            RegraCategoria.id == regra_id, RegraCategoria.usuario_id == usuario.id
        )
    )
    if regra is None:
        raise HTTPException(404, "Regra não encontrada.")
    db.delete(regra)
    db.commit()
    return Response(status_code=204)
