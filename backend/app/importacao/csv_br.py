"""Leitor de CSV de bancos brasileiros.

Cada banco tem um layout. Em vez de um leitor por banco, procuramos a linha de
cabeçalho (nas primeiras linhas, porque alguns bancos põem nome e período antes)
e reconhecemos as colunas pelo nome:

- data: "Data", "Data Lançamento", "date"...
- valor: "Valor", "amount"... ou duas colunas, "Crédito"/"Entrada" e "Débito"/"Saída";
- descrição: "Descrição", "Histórico", "title"... (várias são juntadas com " - ");
- identificador: "Identificador" (Nubank), usado contra duplicatas.

No CSV da fatura do Nubank (date, title, amount) o valor positivo é gasto, então o
sinal é invertido. Linhas de saldo ("SALDO ANTERIOR", "SALDO DO DIA") são ignoradas.
"""

import csv
import io
import re
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from app.importacao.texto import decodificar, ler_valor, limpar, normalizar
from app.importacao.tipos import ArquivoInvalido, LancamentoLido

_LINHAS_PROCURA = 30
_DELIMITADORES = (";", ",", "\t", "|")

_NOMES_DATA = {
    "data",
    "date",
    "data lancamento",
    "data do lancamento",
    "data de lancamento",
    "data movimento",
    "data da movimentacao",
    "data mov.",
    "dt lancamento",
    "data transacao",
}
_NOMES_VALOR = {"valor", "amount", "value", "valor (r$)", "valor r$", "valor em r$", "quantia"}
_NOMES_CREDITO = {"credito", "credito (r$)", "entrada", "entradas", "entrada (r$)"}
_NOMES_DEBITO = {"debito", "debito (r$)", "saida", "saidas", "saida (r$)"}
_NOMES_DESCRICAO = {
    "descricao",
    "historico",
    "title",
    "lancamento",
    "estabelecimento",
    "memo",
    "detalhes",
    "description",
    "descricao/historico",
    "complemento",
}
_NOMES_ID = {"identificador", "id", "fitid", "id transacao"}

_DATA_BR = re.compile(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{2}|\d{4})$")
_DATA_ISO = re.compile(r"(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T].*)?$")


@dataclass
class _Layout:
    linha_cabecalho: int
    data: int
    descricao: list[int] = field(default_factory=list)
    valor: int | None = None
    credito: int | None = None
    debito: int | None = None
    identificador: int | None = None
    inverter_sinal: bool = False


def _achar_layout(linhas: list[list[str]]) -> _Layout | None:
    for i, linha in enumerate(linhas[:_LINHAS_PROCURA]):
        nomes = [normalizar(c) for c in linha]

        def achar(conjunto: set[str], nomes: list[str] = nomes) -> int | None:
            return next((j for j, n in enumerate(nomes) if n in conjunto), None)

        col_data = achar(_NOMES_DATA)
        if col_data is None:
            continue
        layout = _Layout(
            linha_cabecalho=i,
            data=col_data,
            descricao=[j for j, n in enumerate(nomes) if n in _NOMES_DESCRICAO],
            valor=achar(_NOMES_VALOR),
            credito=achar(_NOMES_CREDITO),
            debito=achar(_NOMES_DEBITO),
            identificador=achar(_NOMES_ID),
            inverter_sinal={"title", "amount"} <= set(nomes),
        )
        tem_valor = layout.valor is not None or (
            layout.credito is not None and layout.debito is not None
        )
        if tem_valor and layout.descricao:
            return layout
    return None


def _data(bruto: str) -> date | None:
    s = bruto.strip()
    try:
        if m := _DATA_BR.match(s):
            dia, mes, ano = (int(g) for g in m.groups())
            return date(ano + 2000 if ano < 100 else ano, mes, dia)
        if m := _DATA_ISO.match(s):
            ano, mes, dia = (int(g) for g in m.groups())
            return date(ano, mes, dia)
    except ValueError:
        return None
    return None


def _celula(linha: list[str], j: int | None) -> str:
    return linha[j].strip() if j is not None and j < len(linha) else ""


def _valor_da_linha(linha: list[str], layout: _Layout) -> Decimal | None:
    if layout.valor is not None and (bruto := _celula(linha, layout.valor)):
        valor = ler_valor(bruto)
        return -valor if layout.inverter_sinal else valor
    credito, debito = _celula(linha, layout.credito), _celula(linha, layout.debito)
    if credito:
        return abs(ler_valor(credito))
    if debito:
        return -abs(ler_valor(debito))
    return None


def _dividir(texto: str) -> tuple[list[list[str]], _Layout]:
    for delim in _DELIMITADORES:
        try:
            linhas = [linha for linha in csv.reader(io.StringIO(texto), delimiter=delim) if linha]
        except csv.Error:
            continue
        if (layout := _achar_layout(linhas)) is not None:
            return linhas, layout
    raise ArquivoInvalido(
        "Não reconheci as colunas do CSV. Ele precisa ter data, descrição e valor."
    )


def ler_csv(conteudo: bytes) -> list[LancamentoLido]:
    linhas, layout = _dividir(decodificar(conteudo))

    lidos = []
    for linha in linhas[layout.linha_cabecalho + 1 :]:
        data = _data(_celula(linha, layout.data))
        if data is None:
            continue  # rodapé, linha de total, linha em branco
        descricao = " - ".join(d for j in layout.descricao if (d := limpar(_celula(linha, j))))
        if normalizar(descricao).replace(" ", "").startswith("saldo"):
            continue
        valor = _valor_da_linha(linha, layout)
        if valor is None:
            continue
        lidos.append(
            LancamentoLido(
                data=data,
                descricao=descricao,
                valor=valor,
                fitid=_celula(linha, layout.identificador) or None,
            )
        )

    if not lidos:
        raise ArquivoInvalido("Não encontrei lançamentos no CSV.")
    return lidos
