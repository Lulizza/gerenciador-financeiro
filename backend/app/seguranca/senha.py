"""Hash de senha com argon2id."""

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

_hasher = PasswordHasher()

# Usado quando o e-mail não existe, para o login levar o mesmo tempo
# e não revelar quais e-mails estão cadastrados.
_HASH_FICTICIO = _hasher.hash("senha-ficticia-para-tempo-constante")

SENHA_MIN = 8


def normalizar_email(email: str) -> str:
    return email.strip().lower()


def gerar_hash(senha: str) -> str:
    return _hasher.hash(senha)


def verificar_senha(senha_hash: str | None, senha: str) -> bool:
    try:
        return _hasher.verify(senha_hash or _HASH_FICTICIO, senha) and senha_hash is not None
    except (VerificationError, InvalidHashError):
        return False


def precisa_rehash(senha_hash: str) -> bool:
    return _hasher.check_needs_rehash(senha_hash)
