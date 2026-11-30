"""Leitor de OFX 1.x (SGML, sem fechamento nas folhas) e 2.x (XML).

Os dois formatos têm um bloco <STMTTRN> por lançamento. Dentro dele, cada campo
é lido até o próximo "<" ou fim de linha, o que serve para os dois formatos sem
precisar de parser XML (e sem os riscos de entidades externas).
"""

import html
import re
from datetime import date
from decimal import Decimal, InvalidOperation

from app.importacao.texto import decodificar, limpar
from app.importacao.tipos import ArquivoInvalido, LancamentoLido

_BLOCO = re.compile(r"<STMTTRN>(.*?)(?:</STMTTRN>|(?=<STMTTRN>)|(?=</BANKTRANLIST>))", re.S | re.I)
_CAMPO = re.compile(r"<([A-Z0-9.]+)>([^<\r\n]*)", re.I)


def parece_ofx(conteudo: bytes) -> bool:
    inicio = conteudo[:4096].upper()
    return inicio.lstrip().startswith(b"OFXHEADER") or b"<OFX>" in inicio


def _campos(bloco: str) -> dict[str, str]:
    campos: dict[str, str] = {}
    for nome, valor in _CAMPO.findall(bloco):
        campos.setdefault(nome.upper(), html.unescape(valor).strip())
    return campos


def _data(bruto: str) -> date:
    # AAAAMMDD[HHMMSS[.XXX]][[-3:BRT]]: só a data interessa.
    if not re.match(r"\d{8}", bruto):
        raise ArquivoInvalido("Data em formato desconhecido no OFX.")
    try:
        return date(int(bruto[:4]), int(bruto[4:6]), int(bruto[6:8]))
    except ValueError as exc:
        raise ArquivoInvalido("Data inválida no OFX.") from exc


def _valor(bruto: str) -> Decimal:
    # O padrão usa ponto decimal ("-1234.5"); alguns bancos mandam vírgula.
    s = bruto.strip().replace(" ", "")
    if "," in s and "." not in s:
        s = s.replace(",", ".")
    try:
        valor = Decimal(s)
        exato = valor.is_finite() and valor == valor.quantize(Decimal("0.01"))
    except InvalidOperation as exc:
        raise ArquivoInvalido("Valor em formato desconhecido no OFX.") from exc
    if not exato:
        raise ArquivoInvalido("Valor inválido no OFX.")
    return valor


def _descricao(campos: dict[str, str]) -> str:
    nome, memo = limpar(campos.get("NAME", "")), limpar(campos.get("MEMO", ""))
    if nome and memo and nome.casefold() not in memo.casefold():
        return f"{nome} - {memo}"
    return memo or nome


def ler_ofx(conteudo: bytes) -> list[LancamentoLido]:
    texto = decodificar(conteudo)
    blocos = _BLOCO.findall(texto)
    if not blocos:
        raise ArquivoInvalido("Não encontrei lançamentos no arquivo OFX.")

    lidos = []
    for bloco in blocos:
        campos = _campos(bloco)
        if "DTPOSTED" not in campos or "TRNAMT" not in campos:
            raise ArquivoInvalido("Lançamento sem data ou valor no OFX.")
        lidos.append(
            LancamentoLido(
                data=_data(campos["DTPOSTED"]),
                descricao=_descricao(campos),
                valor=_valor(campos["TRNAMT"]),
                fitid=campos.get("FITID") or None,
            )
        )
    return lidos
