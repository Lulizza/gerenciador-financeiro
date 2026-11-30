from decimal import Decimal

import pytest

from app.dinheiro import centavos_para_decimal, decimal_para_centavos


def test_centavos_para_decimal():
    assert centavos_para_decimal(12345) == Decimal("123.45")
    assert centavos_para_decimal(5) == Decimal("0.05")
    assert str(centavos_para_decimal(100)) == "1.00"


def test_decimal_para_centavos_e_exato():
    assert decimal_para_centavos(Decimal("0.1") + Decimal("0.2")) == 30
    assert decimal_para_centavos(Decimal("2850")) == 285000
    assert decimal_para_centavos(Decimal("99.80")) == 9980


def test_ida_e_volta():
    for c in (0, 1, 99, 100, 11970, 10_000_000_00):
        assert decimal_para_centavos(centavos_para_decimal(c)) == c


def test_recusa_mais_de_duas_casas():
    with pytest.raises(ValueError):
        decimal_para_centavos(Decimal("1.005"))


def test_recusa_float():
    with pytest.raises(TypeError):
        decimal_para_centavos(0.3)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        centavos_para_decimal(1.5)  # type: ignore[arg-type]


def test_recusa_infinito():
    with pytest.raises(ValueError):
        decimal_para_centavos(Decimal("Infinity"))
