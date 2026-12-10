"""Administração pela linha de comando (não há cadastro aberto no app).

uv run python -m app.cli criar-lar "Casa"
uv run python -m app.cli criar-usuario --lar 1 --email voce@exemplo.com --nome Você
uv run python -m app.cli trocar-senha --email voce@exemplo.com
uv run python -m app.cli regras-padrao --lar 1
uv run python -m app.cli listar
"""

import argparse
import getpass
import sys
from collections.abc import Callable

from sqlalchemy import Engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import criar_engine
from app.models import Categoria, Lar, OrigemRegra, RegraCategoria, Usuario
from app.seed import criar_lar, criar_regras_padrao
from app.seguranca.senha import SENHA_MIN, gerar_hash, normalizar_email
from app.seguranca.sessao import encerrar_todas


def _ler_senha_terminal() -> str:
    senha = getpass.getpass("Senha: ")
    if senha != getpass.getpass("Repita a senha: "):
        raise ValueError("As senhas não conferem.")
    return senha


def _senha_valida(ler_senha: Callable[[], str]) -> str:
    senha = ler_senha()
    if len(senha) < SENHA_MIN:
        raise ValueError(f"A senha precisa ter pelo menos {SENHA_MIN} caracteres.")
    return senha


def _criar_lar(db: Session, args: argparse.Namespace, _ler: Callable[[], str]) -> str:
    lar = criar_lar(db, args.nome.strip())
    db.commit()
    return f"Lar {lar.id} criado: {lar.nome}"


def _criar_usuario(db: Session, args: argparse.Namespace, ler: Callable[[], str]) -> str:
    if db.get(Lar, args.lar) is None:
        raise ValueError(f"Lar {args.lar} não existe.")
    usuario = Usuario(
        lar_id=args.lar,
        nome=args.nome.strip(),
        email=normalizar_email(args.email),
        senha_hash=gerar_hash(_senha_valida(ler)),
    )
    db.add(usuario)
    try:
        db.commit()
    except IntegrityError as exc:
        raise ValueError("Já existe um usuário com esse e-mail.") from exc
    return f"Usuário {usuario.id} criado: {usuario.email}"


def _trocar_senha(db: Session, args: argparse.Namespace, ler: Callable[[], str]) -> str:
    email = normalizar_email(args.email)
    usuario = db.scalar(select(Usuario).where(Usuario.email == email))
    if usuario is None:
        raise ValueError("Usuário não encontrado.")
    usuario.senha_hash = gerar_hash(_senha_valida(ler))
    encerrar_todas(db, usuario.id)  # desloga de todos os aparelhos
    db.commit()
    return f"Senha trocada para {email}. As sessões abertas foram encerradas."


def _regras_padrao(db: Session, args: argparse.Namespace, _ler: Callable[[], str]) -> str:
    """Para lares criados antes das regras existirem. Não faz nada se já houver regras."""
    if db.get(Lar, args.lar) is None:
        raise ValueError(f"Lar {args.lar} não existe.")
    ja_tem = db.scalar(
        select(RegraCategoria.id).where(
            RegraCategoria.lar_id == args.lar, RegraCategoria.origem == OrigemRegra.PADRAO
        )
    )
    if ja_tem is not None:
        return f"Lar {args.lar} já tem as regras padrão."
    categorias = list(db.scalars(select(Categoria).where(Categoria.lar_id == args.lar)))
    criar_regras_padrao(db, args.lar, categorias)
    db.commit()
    return f"Regras padrão criadas no lar {args.lar}."


def _listar(db: Session, _args: argparse.Namespace, _ler: Callable[[], str]) -> str:
    linhas = []
    for lar in db.scalars(select(Lar).order_by(Lar.id)):
        linhas.append(f"Lar {lar.id}: {lar.nome}")
        linhas += [f"  usuário {u.id}: {u.nome} <{u.email}>" for u in lar.usuarios]
    return "\n".join(linhas) or "Nenhum lar cadastrado."


def main(
    argv: list[str] | None = None,
    engine: Engine | None = None,
    ler_senha: Callable[[], str] = _ler_senha_terminal,
) -> int:
    p = argparse.ArgumentParser(prog="python -m app.cli", description="Administração do Fluxo")
    sub = p.add_subparsers(dest="comando", required=True)

    s = sub.add_parser("criar-lar", help="cria um lar com as categorias padrão")
    s.add_argument("nome")
    s.set_defaults(acao=_criar_lar)

    s = sub.add_parser("criar-usuario", help="cria um usuário num lar (pede a senha)")
    s.add_argument("--lar", type=int, required=True)
    s.add_argument("--email", required=True)
    s.add_argument("--nome", required=True)
    s.set_defaults(acao=_criar_usuario)

    s = sub.add_parser("trocar-senha", help="troca a senha e encerra as sessões")
    s.add_argument("--email", required=True)
    s.set_defaults(acao=_trocar_senha)

    s = sub.add_parser("regras-padrao", help="cria as regras padrão num lar antigo")
    s.add_argument("--lar", type=int, required=True)
    s.set_defaults(acao=_regras_padrao)

    s = sub.add_parser("listar", help="lista lares e usuários")
    s.set_defaults(acao=_listar)

    args = p.parse_args(argv)
    engine = engine or criar_engine(get_settings().database_url)
    with Session(engine, expire_on_commit=False) as db:
        try:
            print(args.acao(db, args, ler_senha))
        except ValueError as exc:
            print(f"Erro: {exc}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
