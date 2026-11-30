"""Leitura de OFX e CSV de vários bancos, sem banco de dados."""

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from app.importacao.leitor import ler_extrato
from app.importacao.texto import ler_valor, normalizar
from app.importacao.tipos import ArquivoInvalido
from app.models import FormatoArquivo

EXTRATOS = Path(__file__).parent / "extratos"


def ler(nome: str):
    return ler_extrato((EXTRATOS / nome).read_bytes())


def resumo(lidos):
    return [(x.data, x.descricao, x.valor) for x in lidos]


# --- valores ---


@pytest.mark.parametrize(
    ("bruto", "esperado"),
    [
        ("1.234,56", "1234.56"),
        ("-1.234,56", "-1234.56"),
        ("1,234.56", "1234.56"),
        ("-12.50", "-12.50"),
        ("12,5", "12.50"),
        ("1.234", "1234"),
        ("1.234.567", "1234567"),
        ("R$ 10,00", "10.00"),
        ("R$\xa0-10,00", "-10.00"),
        ("(32,90)", "-32.90"),
        ("10,00 D", "-10.00"),
        ("10,00 C", "10.00"),
        ("10,00-", "-10.00"),
        ("+7", "7"),
    ],
)
def test_ler_valor(bruto, esperado):
    assert ler_valor(bruto) == Decimal(esperado)


@pytest.mark.parametrize("bruto", ["", "abc", "1,2,3x", "10,0001", "9" * 100])
def test_valor_invalido(bruto):
    with pytest.raises(ArquivoInvalido):
        ler_valor(bruto)


def test_normalizar():
    assert normalizar("  PADARIA   Pão  Quente ") == "padaria pao quente"


# --- OFX ---


def test_ofx_sgml_em_cp1252():
    formato, lidos = ler("sgml_cp1252.ofx")
    assert formato == FormatoArquivo.OFX
    assert resumo(lidos) == [
        (date(2026, 10, 5), "Salário ACME Ltda", Decimal("5000.00")),
        (date(2026, 10, 7), "Aluguel Outubro & condomínio", Decimal("-1800.00")),
        (date(2026, 10, 12), "PADARIA PÃO QUENTE", Decimal("-45.90")),
        (date(2026, 10, 20), "Estorno zerado", Decimal("0.00")),
    ]
    assert [x.fitid for x in lidos] == ["abc-001", "abc-002", "abc-003", "abc-004"]


def test_ofx_xml_junta_nome_e_memo():
    formato, lidos = ler("xml_dois_meses.ofx")
    assert formato == FormatoArquivo.OFX
    assert resumo(lidos) == [
        (date(2026, 10, 30), "Uber *Viagem", Decimal("-30.00")),
        (date(2026, 11, 2), "Farmácia - Drogaria São João", Decimal("-55.5")),
    ]


def test_ofx_sem_lancamentos():
    with pytest.raises(ArquivoInvalido, match="Não encontrei lançamentos"):
        ler_extrato(b"OFXHEADER:100\n<OFX><BANKTRANLIST></BANKTRANLIST></OFX>")


@pytest.mark.parametrize("valor", ["abc", "1.234", "Infinity", "1E999999"])
def test_ofx_valor_invalido(valor):
    ofx = f"<OFX><STMTTRN><DTPOSTED>20261001<TRNAMT>{valor}<MEMO>x</STMTTRN></OFX>"
    with pytest.raises(ArquivoInvalido):
        ler_extrato(ofx.encode())


# --- CSV ---


def test_csv_nubank_conta():
    formato, lidos = ler("nubank_conta.csv")
    assert formato == FormatoArquivo.CSV
    assert [x.valor for x in lidos] == [
        Decimal("-12.50"),
        Decimal("-12.50"),
        Decimal("1500.00"),
        Decimal("-89.90"),
    ]
    assert lidos[0].fitid == "6a1f-01"
    assert lidos[2].descricao.startswith("Transferência recebida pelo Pix")


def test_csv_fatura_nubank_inverte_o_sinal():
    _, lidos = ler("nubank_fatura.csv")
    assert resumo(lidos) == [
        (date(2026, 10, 2), "iFood *Restaurante", Decimal("-42.30")),
        (date(2026, 10, 5), "Pagamento recebido", Decimal("500.00")),
        (date(2026, 10, 9), "Posto Shell", Decimal("-150.00")),
    ]


def test_csv_inter_com_linhas_antes_do_cabecalho():
    _, lidos = ler("inter.csv")
    assert resumo(lidos) == [
        (date(2026, 10, 2), "Pix recebido - Cp :00000000-Maria Silva", Decimal("1200.00")),
        (date(2026, 10, 4), "Pix enviado - Cp :00000000-Mercado Bom", Decimal("-350.75")),
        (date(2026, 10, 4), "Pix enviado - Cp :00000000-Mercado Bom", Decimal("-350.75")),
    ]


def test_csv_credito_debito_ignora_saldo():
    _, lidos = ler("credito_debito_cp1252.csv")
    assert resumo(lidos) == [
        (date(2026, 10, 1), "PIX TRANSF JOAO", Decimal("250.00")),
        (date(2026, 10, 2), "CONTA DE LUZ", Decimal("-180.40")),
        (date(2026, 10, 5), "TAR PACOTE SERV", Decimal("-32.90")),
    ]


def test_csv_sem_colunas_conhecidas():
    with pytest.raises(ArquivoInvalido, match="Não reconheci as colunas"):
        ler_extrato(b"nome,idade\nana,30\n")


# --- formato ---


def test_pdf_ainda_nao():
    with pytest.raises(ArquivoInvalido, match="PDF"):
        ler_extrato(b"%PDF-1.7\n...")


@pytest.mark.parametrize("conteudo", [b"", b"   \n", b"\x89PNG\r\n\x1a\n\x00\x00"])
def test_vazio_ou_binario(conteudo):
    with pytest.raises(ArquivoInvalido):
        ler_extrato(conteudo)
