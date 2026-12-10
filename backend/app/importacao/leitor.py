"""Escolhe o leitor pelo conteúdo do arquivo (não pela extensão, que pode mentir)."""

from app.importacao.csv_br import ler_csv
from app.importacao.ofx import ler_ofx, parece_ofx
from app.importacao.tipos import ArquivoInvalido, LancamentoLido
from app.models import FormatoArquivo


def ler_extrato(conteudo: bytes) -> tuple[FormatoArquivo, list[LancamentoLido]]:
    if not conteudo.strip():
        raise ArquivoInvalido("O arquivo está vazio.")
    if conteudo.lstrip()[:5] == b"%PDF-":
        raise ArquivoInvalido("A leitura de PDF ainda não está disponível. Envie OFX ou CSV.")
    if parece_ofx(conteudo):
        return FormatoArquivo.OFX, ler_ofx(conteudo)
    if b"\x00" in conteudo[:4096]:
        raise ArquivoInvalido("Formato não reconhecido. Envie OFX ou CSV.")
    return FormatoArquivo.CSV, ler_csv(conteudo)
