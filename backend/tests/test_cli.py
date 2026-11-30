from sqlalchemy import func, select

from app.cli import main
from app.models import Categoria, Sessao
from tests.conftest import logar

SENHA = "uma-senha-boa"


def _cli(app, *argv, senha=SENHA):
    return main(list(argv), engine=app.state.engine, ler_senha=lambda: senha)


def test_criar_lar_e_usuario_e_logar(app, db, cliente, capsys):
    assert _cli(app, "criar-lar", "Casa") == 0
    assert db.scalar(select(func.count()).select_from(Categoria)) > 0

    assert _cli(app, "criar-usuario", "--lar", "1", "--email", "Ana@Ex.com", "--nome", "Ana") == 0
    logar(cliente, "ana@ex.com", SENHA)

    assert _cli(app, "listar") == 0
    assert "Ana <ana@ex.com>" in capsys.readouterr().out


def test_senha_curta_recusada(app, capsys):
    _cli(app, "criar-lar", "Casa")
    assert (
        _cli(
            app, "criar-usuario", "--lar", "1", "--email", "a@ex.com", "--nome", "A", senha="curta"
        )
        == 1
    )
    assert "pelo menos 8" in capsys.readouterr().err


def test_email_repetido_e_lar_inexistente(app, capsys):
    _cli(app, "criar-lar", "Casa")
    _cli(app, "criar-usuario", "--lar", "1", "--email", "a@ex.com", "--nome", "A")
    assert _cli(app, "criar-usuario", "--lar", "1", "--email", "A@ex.com", "--nome", "B") == 1
    assert _cli(app, "criar-usuario", "--lar", "9", "--email", "b@ex.com", "--nome", "B") == 1
    err = capsys.readouterr().err
    assert "Já existe" in err and "Lar 9 não existe" in err


def test_trocar_senha_encerra_sessoes(app, db, cliente):
    _cli(app, "criar-lar", "Casa")
    _cli(app, "criar-usuario", "--lar", "1", "--email", "a@ex.com", "--nome", "A")
    logar(cliente, "a@ex.com", SENHA)

    assert _cli(app, "trocar-senha", "--email", "a@ex.com", senha="outra-senha-boa") == 0
    assert db.scalar(select(func.count()).select_from(Sessao)) == 0
    assert cliente.get("/api/auth/me").status_code == 401
    logar(cliente, "a@ex.com", "outra-senha-boa")
