"""Texto: decodificação de arquivos de banco e normalização de descrições e valores."""

import re
import unicodedata
from decimal import Decimal, InvalidOperation

from app.importacao.tipos import ArquivoInvalido

_ESPACOS = re.compile(r"\s+")


def decodificar(conteudo: bytes) -> str:
    """UTF-8 (com ou sem BOM) ou, se não for, Windows-1252, comum em bancos brasileiros."""
    try:
        return conteudo.decode("utf-8-sig")
    except UnicodeDecodeError:
        return conteudo.decode("cp1252", errors="replace")


def limpar(texto: str) -> str:
    """Espaços simples e sem espaços nas pontas."""
    return _ESPACOS.sub(" ", texto).strip()


def normalizar(texto: str) -> str:
    """Minúsculas, sem acento e com espaços simples. Usada pelas regras de categoria."""
    sem_acento = "".join(
        c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c)
    )
    return limpar(sem_acento.casefold())


def ler_valor(bruto: str) -> Decimal:
    """Lê valores como "1.234,56", "-1234.56", "R$ 10,00", "(10,00)" e "10,00 D".

    Com só um tipo de separador, ele é decimal, a não ser que tenha exatamente três
    dígitos depois (dinheiro tem duas casas): "1.234" é mil duzentos e trinta e quatro.
    """
    s = bruto.strip().replace("\xa0", "").replace(" ", "").upper().replace("R$", "")
    negativo = False
    if s.startswith("(") and s.endswith(")"):
        negativo, s = True, s[1:-1]
    if s.endswith(("D", "-")):
        negativo, s = True, s[:-1]
    elif s.endswith("C"):
        s = s[:-1]
    if s.startswith("+"):
        s = s[1:]
    elif s.startswith("-"):
        negativo, s = not negativo, s[1:]

    if not s or not re.fullmatch(r"[\d.,]+", s):
        raise ArquivoInvalido("Valor em formato desconhecido.")

    ultimo_ponto, ultima_virgula = s.rfind("."), s.rfind(",")
    if ultimo_ponto >= 0 and ultima_virgula >= 0:
        decimal_sep = "." if ultimo_ponto > ultima_virgula else ","
    elif ultimo_ponto >= 0 or ultima_virgula >= 0:
        sep = "." if ultimo_ponto >= 0 else ","
        depois = len(s) - s.rfind(sep) - 1
        decimal_sep = None if (depois == 3 or s.count(sep) > 1) else sep
    else:
        decimal_sep = None

    if decimal_sep is None:
        normal = s.replace(".", "").replace(",", "")
    else:
        milhar = "," if decimal_sep == "." else "."
        inteiro, _, fracao = s.rpartition(decimal_sep)
        normal = inteiro.replace(milhar, "") + "." + fracao

    try:
        valor = Decimal(normal)
        exato = valor == valor.quantize(Decimal("0.01"))
    except InvalidOperation as exc:
        raise ArquivoInvalido("Valor em formato desconhecido.") from exc
    if not exato:
        raise ArquivoInvalido("Valor com mais de duas casas decimais.")
    return -valor if negativo else valor
