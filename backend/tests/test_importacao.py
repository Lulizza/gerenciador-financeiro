"""Envio de extrato pela API: meses, conflito, substituir, mesclar e isolamento."""

from pathlib import Path

import pytest
from sqlalchemy import func, select

from app.models import Categoria, Conta, Importacao, Lancamento, Mes, TipoLancamento
from app.seed import criar_lar
from tests.conftest import criar_usuario, logar

EXTRATOS = Path(__file__).parent / "extratos"


@pytest.fixture
def casa(db, novo_cliente):
    lar = criar_lar(db, "Casa")
    db.commit()
    ana = criar_usuario(db, lar.id, "ana@ex.com")
    criar_usuario(db, lar.id, "bia@ex.com")
    cliente = logar(novo_cliente(), "ana@ex.com")
    conta = cliente.post("/api/contas", json={"nome": "Nubank"}).json()
    return {"ana": ana, "cliente": cliente, "conta_id": conta["id"], "novo_cliente": novo_cliente}


def enviar(cliente, conta_id, nome="nubank_conta.csv", conteudo=None, modo=None):
    dados = {"conta_id": str(conta_id)}
    if modo:
        dados["modo"] = modo
    corpo = conteudo if conteudo is not None else (EXTRATOS / nome).read_bytes()
    return cliente.post("/api/importacoes", data=dados, files={"arquivo": (nome, corpo)})


def lancamentos(db, conta_id):
    return db.scalars(
        select(Lancamento).where(Lancamento.conta_id == conta_id).order_by(Lancamento.id)
    ).all()


# --- contas ---


def test_criar_conta(casa):
    c = casa["cliente"]
    assert c.post("/api/contas", json={"nome": "  Itaú  "}).json()["nome"] == "Itaú"
    assert [x["nome"] for x in c.get("/api/contas").json()] == ["Itaú", "Nubank"]


@pytest.mark.parametrize("nome", ["", "   ", "x" * 41])
def test_conta_com_nome_invalido(casa, nome):
    assert casa["cliente"].post("/api/contas", json={"nome": nome}).status_code == 422


def test_conta_repetida(casa):
    r = casa["cliente"].post("/api/contas", json={"nome": "Nubank"})
    assert r.status_code == 409
    assert r.json() == {"erro": "Você já tem uma conta com esse nome."}


def test_mesmo_nome_de_conta_para_outra_pessoa(casa):
    bia = logar(casa["novo_cliente"](), "bia@ex.com")
    assert bia.post("/api/contas", json={"nome": "Nubank"}).status_code == 201


# --- importação ---


def test_importa_csv(casa, db):
    r = enviar(casa["cliente"], casa["conta_id"])
    assert r.status_code == 201, r.text
    corpo = r.json()
    assert corpo["formato"] == "csv"
    assert (corpo["qtd_lidos"], corpo["qtd_inseridos"], corpo["qtd_ignorados"]) == (4, 4, 0)
    assert (corpo["inicio"], corpo["fim"]) == ("2026-10-01", "2026-10-15")
    assert corpo["meses"] == [{"ano_mes": "2026-10", "qtd_lidos": 4, "qtd_inseridos": 4}]

    lancs = lancamentos(db, casa["conta_id"])
    assert [(x.valor_centavos, x.tipo) for x in lancs] == [
        (1250, TipoLancamento.SAIDA),
        (1250, TipoLancamento.SAIDA),
        (150000, TipoLancamento.ENTRADA),
        (8990, TipoLancamento.SAIDA),
    ]
    assert lancs[0].descricao_norm == "compra no debito - cafe do ze"
    assert all(x.importacao_id == corpo["id"] for x in lancs)

    nomes = {c.id: c.nome for c in db.scalars(select(Categoria).where(Categoria.lar_id == 1)).all()}
    assert [nomes[x.categoria_id] for x in lancs] == [
        "Outros",  # "cafe do ze" não é nenhuma regra
        "Outros",
        "Pix recebido",
        "Assinaturas",
    ]

    imp = db.get(Importacao, corpo["id"])
    assert (imp.nome_arquivo, imp.qtd_lidos, imp.qtd_inseridos) == ("nubank_conta.csv", 4, 4)


def test_ofx_ignora_valor_zero(casa):
    corpo = enviar(casa["cliente"], casa["conta_id"], "sgml_cp1252.ofx").json()
    assert corpo["formato"] == "ofx"
    assert (corpo["qtd_lidos"], corpo["qtd_inseridos"], corpo["qtd_ignorados"]) == (4, 3, 1)


def test_extrato_de_dois_meses_cria_duas_paginas(casa, db):
    corpo = enviar(casa["cliente"], casa["conta_id"], "xml_dois_meses.ofx").json()
    assert [m["ano_mes"] for m in corpo["meses"]] == ["2026-10", "2026-11"]
    assert db.scalars(select(Mes.ano_mes).order_by(Mes.ano_mes)).all() == ["2026-10", "2026-11"]


def test_mes_ja_importado_pergunta_o_que_fazer(casa, db):
    c, conta = casa["cliente"], casa["conta_id"]
    enviar(c, conta, "xml_dois_meses.ofx")
    r = enviar(c, conta, "nubank_conta.csv")
    assert r.status_code == 409
    assert r.json()["meses_existentes"] == ["2026-10"]
    assert len(lancamentos(db, conta)) == 2  # nada mudou


def test_mesclar_nao_duplica(casa, db):
    c, conta = casa["cliente"], casa["conta_id"]
    enviar(c, conta)
    r = enviar(c, conta, modo="mesclar")
    assert r.status_code == 201
    assert (r.json()["qtd_lidos"], r.json()["qtd_inseridos"]) == (4, 0)
    assert len(lancamentos(db, conta)) == 4


def test_mesclar_mantem_cafes_iguais_e_acrescenta_novos(casa, db):
    """Dois lançamentos idênticos sem identificador continuam sendo dois."""
    c, conta = casa["cliente"], casa["conta_id"]
    enviar(c, conta, "inter.csv")
    assert len(lancamentos(db, conta)) == 3

    mais_um = (EXTRATOS / "inter.csv").read_text(encoding="utf-8-sig") + (
        '04/10/2026;Pix enviado ;"Cp :00000000-Mercado Bom";-350,75;1.382,31\n'
    )
    r = enviar(c, conta, "inter.csv", mais_um.encode(), modo="mesclar")
    assert r.json()["qtd_inseridos"] == 1
    assert len(lancamentos(db, conta)) == 4


def test_substituir_troca_so_a_conta_e_os_meses_do_extrato(casa, db):
    c, conta = casa["cliente"], casa["conta_id"]
    itau = c.post("/api/contas", json={"nome": "Itaú"}).json()["id"]
    enviar(c, conta, "xml_dois_meses.ofx")  # outubro e novembro
    enviar(c, itau, "nubank_conta.csv")  # outubro, outra conta

    r = enviar(c, conta, "nubank_conta.csv", modo="substituir")  # só outubro
    assert r.status_code == 201
    datas = [x.data.isoformat() for x in lancamentos(db, conta)]
    assert "2026-10-30" not in datas  # o de outubro foi trocado
    assert "2026-11-02" in datas  # novembro ficou
    assert len(lancamentos(db, itau)) == 4  # a outra conta não mudou


def test_mesmo_mes_em_outra_conta_nao_e_conflito(casa):
    c = casa["cliente"]
    itau = c.post("/api/contas", json={"nome": "Itaú"}).json()["id"]
    enviar(c, casa["conta_id"])
    assert enviar(c, itau).status_code == 201


def test_fitid_repetido_no_arquivo_nao_quebra(casa, db):
    csv_ = b"Data,Valor,Identificador,Descricao\n01/10/2026,-1.00,X,a\n02/10/2026,-2.00,X,b\n"
    r = enviar(casa["cliente"], casa["conta_id"], "x.csv", csv_)
    assert r.status_code == 201
    assert r.json()["qtd_inseridos"] == 2


@pytest.mark.parametrize(
    ("conteudo", "trecho"),
    [
        (b"", "vazio"),
        (b"%PDF-1.4 ...", "PDF"),
        (b"nome,idade\nana,30\n", "colunas"),
        (b"Data,Valor,Descricao\n01/10/2026,0,nada\n", "com valor"),
        (b"Data,Valor,Descricao\n01/10/1850,-1,velho\n", "data fora"),
        (b"Data,Valor,Descricao\n01/10/2026,-99999999999,muito\n", "alto demais"),
    ],
)
def test_arquivo_invalido(casa, db, conteudo, trecho):
    r = enviar(casa["cliente"], casa["conta_id"], "x.csv", conteudo)
    assert r.status_code == 422
    assert trecho in r.json()["erro"]
    assert db.scalar(select(func.count()).select_from(Mes)) == 0


def test_arquivo_grande_demais(casa, monkeypatch):
    monkeypatch.setattr("app.api.importacoes.TAMANHO_MAXIMO", 100)
    r = enviar(casa["cliente"], casa["conta_id"])
    assert r.status_code == 413


def test_nome_do_arquivo_sem_pastas(casa, db):
    r = enviar(
        casa["cliente"],
        casa["conta_id"],
        "C:\\Users\\ana\\extrato.csv",
        (EXTRATOS / "nubank_conta.csv").read_bytes(),
    )
    assert db.get(Importacao, r.json()["id"]).nome_arquivo == "extrato.csv"


def test_erro_nao_ecoa_o_extrato(casa):
    r = enviar(
        casa["cliente"],
        casa["conta_id"],
        "x.csv",
        b"Data,Valor,Descricao\n01/10/2026,abc,SEGREDO\n",
    )
    assert r.status_code == 422
    assert "SEGREDO" not in r.text


# --- isolamento e proteções ---


def test_conta_de_outra_pessoa_responde_404(casa, db):
    bia = logar(casa["novo_cliente"](), "bia@ex.com")
    r = enviar(bia, casa["conta_id"])
    assert r.status_code == 404
    assert db.scalar(select(func.count()).select_from(Lancamento)) == 0


def test_precisa_de_login(casa):
    assert enviar(casa["novo_cliente"](), casa["conta_id"]).status_code == 401


def test_precisa_de_protecao_csrf(casa):
    c = casa["cliente"]
    c.headers.pop("X-Fluxo")
    assert enviar(c, casa["conta_id"]).status_code == 403


def test_modo_invalido(casa):
    assert enviar(casa["cliente"], casa["conta_id"], modo="apagar-tudo").status_code == 422


def test_meses_sao_de_cada_pessoa(casa, db):
    enviar(casa["cliente"], casa["conta_id"])
    bia = logar(casa["novo_cliente"](), "bia@ex.com")
    conta_bia = bia.post("/api/contas", json={"nome": "Nubank"}).json()["id"]
    assert enviar(bia, conta_bia).status_code == 201  # sem conflito com o mês da Ana
    assert db.scalar(select(func.count()).select_from(Mes)) == 2
    assert {c.usuario_id for c in db.scalars(select(Conta))} == {1, 2}
