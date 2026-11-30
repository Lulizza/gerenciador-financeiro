from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import Sessao, Usuario
from app.seed import criar_lar
from app.seguranca.rate_limit import LimitadorTentativas
from app.seguranca.senha import gerar_hash, normalizar_email, verificar_senha
from app.seguranca.sessao import criar_sessao, hash_token, validar_sessao

CFG = Settings(_env_file=None, sessao_inatividade_horas=24, sessao_maxima_dias=7)
T0 = datetime(2026, 11, 1, 12, 0, tzinfo=UTC)


# --- senha ---


def test_hash_e_verificacao():
    h = gerar_hash("correta horse")
    assert h.startswith("$argon2id$")
    assert "correta horse" not in h
    assert verificar_senha(h, "correta horse")
    assert not verificar_senha(h, "errada")


def test_usuario_inexistente_nunca_passa():
    assert not verificar_senha(None, "senha-ficticia-para-tempo-constante")
    assert not verificar_senha(None, "qualquer")


def test_hash_corrompido_nao_quebra():
    assert not verificar_senha("isso-nao-e-um-hash", "x")


def test_normalizar_email():
    assert normalizar_email("  Luiza@Exemplo.COM ") == "luiza@exemplo.com"


# --- sessão ---


def _usuario(db: Session) -> Usuario:
    lar = criar_lar(db, "Casa")
    u = Usuario(lar_id=lar.id, nome="A", email="a@ex.com", senha_hash="x")
    db.add(u)
    db.commit()
    return u


def test_token_nao_e_guardado_em_claro(db: Session):
    u = _usuario(db)
    token = criar_sessao(db, u, CFG, T0)
    db.commit()
    s = db.scalar(select(Sessao))
    assert s.token_hash == hash_token(token)
    assert token not in s.token_hash
    assert len(token) >= 40


def test_sessao_valida_e_renovada_no_uso(db: Session):
    u = _usuario(db)
    token = criar_sessao(db, u, CFG, T0)
    db.commit()

    assert validar_sessao(db, token, CFG, T0 + timedelta(minutes=1)).usuario_id == u.id
    # Uso a cada 20 h mantém a sessão viva apesar da inatividade máxima de 24 h.
    t = T0
    for _ in range(5):
        t += timedelta(hours=20)
        assert validar_sessao(db, token, CFG, t) is not None


def test_sessao_expira_por_inatividade(db: Session):
    u = _usuario(db)
    token = criar_sessao(db, u, CFG, T0)
    db.commit()
    assert validar_sessao(db, token, CFG, T0 + timedelta(hours=24)) is None
    assert db.scalar(select(Sessao)) is None  # apagada


def test_sessao_expira_no_prazo_maximo_mesmo_em_uso(db: Session):
    u = _usuario(db)
    token = criar_sessao(db, u, CFG, T0)
    db.commit()
    t = T0
    while t < T0 + timedelta(days=7) - timedelta(hours=12):
        t += timedelta(hours=12)
        assert validar_sessao(db, token, CFG, t) is not None
    assert validar_sessao(db, token, CFG, T0 + timedelta(days=7)) is None


def test_token_desconhecido(db: Session):
    _usuario(db)
    assert validar_sessao(db, "inventado", CFG, T0) is None


# --- limite de tentativas ---


class Relogio:
    def __init__(self) -> None:
        self.t = 1000.0

    def __call__(self) -> float:
        return self.t


def test_bloqueia_depois_do_maximo_e_libera_depois_da_janela():
    r = Relogio()
    lim = LimitadorTentativas(max_falhas=3, janela_segundos=60, relogio=r)
    for _ in range(3):
        assert lim.espera("ip:1", "email:a") == 0
        lim.registrar_falha("ip:1", "email:a")
    assert lim.espera("ip:1", "email:a") == 60

    r.t += 59
    assert lim.espera("email:a") == 1
    r.t += 1
    assert lim.espera("ip:1", "email:a") == 0


def test_bloqueio_por_email_vale_de_outro_ip():
    lim = LimitadorTentativas(max_falhas=2, janela_segundos=60, relogio=Relogio())
    lim.registrar_falha("ip:1", "email:a")
    lim.registrar_falha("ip:2", "email:a")
    assert lim.espera("ip:3", "email:a") > 0
    assert lim.espera("ip:3", "email:b") == 0


def test_limpar_zera_as_falhas():
    lim = LimitadorTentativas(max_falhas=1, janela_segundos=60, relogio=Relogio())
    lim.registrar_falha("email:a")
    lim.limpar("email:a")
    assert lim.espera("email:a") == 0
