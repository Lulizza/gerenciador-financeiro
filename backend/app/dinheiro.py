"""Conversão entre centavos (como o dinheiro é guardado) e Decimal (como é usado).

O banco guarda inteiros em centavos: é exato no SQLite e no PostgreSQL, e SUM()
bate ao centavo. Fora do banco o código só trabalha com Decimal; float nunca.
"""

from decimal import Decimal

_CENTAVO = Decimal("0.01")


def centavos_para_decimal(centavos: int) -> Decimal:
    if not isinstance(centavos, int) or isinstance(centavos, bool):
        raise TypeError("centavos deve ser int")
    return (Decimal(centavos) / 100).quantize(_CENTAVO)


def decimal_para_centavos(valor: Decimal) -> int:
    if not isinstance(valor, Decimal):
        raise TypeError("valor deve ser Decimal")
    if not valor.is_finite():
        raise ValueError("valor inválido")
    if valor != valor.quantize(_CENTAVO):
        raise ValueError("valor com mais de duas casas decimais")
    return int(valor.quantize(_CENTAVO) * 100)
