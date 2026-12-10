"""Tipos comuns aos leitores de extrato."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal


class ArquivoInvalido(ValueError):
    """Arquivo que não deu para ler. A mensagem vai para a pessoa: sem dados do extrato."""


@dataclass(frozen=True)
class LancamentoLido:
    data: date
    descricao: str
    # Com sinal: negativo é saída, positivo é entrada.
    valor: Decimal
    # Identificador do banco (FITID do OFX, "Identificador" do CSV do Nubank).
    fitid: str | None = None
