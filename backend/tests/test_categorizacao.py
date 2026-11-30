"""Categorização: regras padrão, correções que viram regra e isolamento."""

import pytest
from sqlalchemy import func, select

from app.categorizacao import Categorizador, chave_descricao
from app.cli import main as cli
from app.models import Categoria, Lancamento, OrigemRegra, RegraCategoria, TipoLancamento, Usuario
from app.seed import criar_lar
from tests.conftest import criar_usuario, logar

S, E = TipoLancamento.SAIDA, TipoLancamento.ENTRADA


@pytest.fixture
def casa(db, novo_cliente):
    lar = criar_lar(db, "Casa")
    outro = criar_lar(db, "Outro")
    db.commit()
    ana = criar_usuario(db, lar.id, "ana@ex.com")
    criar_usuario(db, lar.id, "bia@ex.com")
    criar_usuario(db, outro.id, "caio@ex.com")
    cats = {
        (c.tipo, c.nome): c.id
        for c in db.scalars(select(Categoria).where(Categoria.lar_id == lar.id))
    }
    return {"ana": ana, "cats": cats, "novo_cliente": novo_cliente, "lar": lar}


def nome_da(db, categoria_id):
    return db.get(Categoria, categoria_id).nome


# --- regras padrão ---


@pytest.mark.parametrize(
    ("tipo", "descricao", "categoria"),
    [
        (S, "compra no debito - ifood *restaurante 123", "Alimentação"),
        (S, "uber *trip help.uber.com", "Transporte"),
        (S, "uber eats pedido 4521", "Alimentação"),  # mais longa vence "uber"
        (S, "auto posto shell br 101", "Transporte"),
        (S, "pagamento de boleto efetuado - netflix", "Assinaturas"),
        (S, "drogaria sao paulo", "Saúde"),
        (S, "aluguel outubro", "Moradia"),
        (S, "composto quimico ltda", "Outros"),  # "posto" só no começo de palavra
        (S, "mercado pago *loja", "Outros"),
        (S, "pix enviado - amilton souza", "Outros"),
        (S, "cafe do ze", "Outros"),
        (E, "pagto salario acme", "Salário"),
        (E, "13o salario acme", "13º salário"),  # mais longa vence "salario"
        (E, "transferencia recebida pelo pix - fulano", "Pix recebido"),
        (E, "estorno compra", "Outras entradas"),
        (E, "salario", "Salário"),
    ],
)
def test_regras_padrao(db, casa, tipo, descricao, categoria):
    cat = Categorizador(db, casa["ana"])
    assert nome_da(db, cat.categoria(tipo, descricao)) == categoria


def test_regra_e_por_tipo(db, casa):
    """Um Pix recebido que é saída (estorno do banco) não vira entrada."""
    cat = Categorizador(db, casa["ana"])
    assert nome_da(db, cat.categoria(S, "pix recebido devolvido")) == "Outros"


@pytest.mark.parametrize(
    ("descricao", "chave"),
    [
        ("ifood *4521", "ifood"),
        ("parcela 3/10 - loja x", "parcela / - loja x"),
        ("uber *trip 12-34", "uber *trip"),
        ("1234", ""),
        ("pix - 123.456.789-00", "pix"),
    ],
)
def test_chave_descricao(descricao, chave):
    assert chave_descricao(descricao) == chave


# --- correção pela API ---


def importar(cliente, csv_: str) -> int:
    conta = cliente.post("/api/contas", json={"nome": "Banco"}).json()["id"]
    r = cliente.post(
        "/api/importacoes",
        data={"conta_id": str(conta)},
        files={"arquivo": ("x.csv", ("Data,Valor,Descricao\n" + csv_).encode())},
    )
    assert r.status_code == 201, r.text
    return conta


def lancs(db, usuario_id):
    return db.scalars(
        select(Lancamento).where(Lancamento.usuario_id == usuario_id).order_by(Lancamento.id)
    ).all()


CSV_FEIRA = (
    "01/10/2026,-40.00,FEIRA DO JOAO 001\n"
    "08/10/2026,-35.00,FEIRA DO JOAO 002\n"
    "09/10/2026,-10.00,BANCA DE JORNAL\n"
    "10/11/2026,-20.00,FEIRA DO JOAO 003\n"
)


def test_correcao_vira_regra_e_atualiza_os_iguais(db, casa):
    ana = logar(casa["novo_cliente"](), "ana@ex.com")
    importar(ana, CSV_FEIRA)
    primeiro = lancs(db, casa["ana"].id)[0]
    alimentacao = casa["cats"][(S, "Alimentação")]

    r = ana.patch(f"/api/lancamentos/{primeiro.id}", json={"categoria_id": alimentacao})
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert corpo["qtd_outros_atualizados"] == 2  # as outras duas feiras, outubro e novembro
    assert corpo["lancamento"]["categoria_manual"] is True
    assert corpo["lancamento"]["valor"] == "40.00"

    db.expire_all()
    nomes = [nome_da(db, x.categoria_id) for x in lancs(db, casa["ana"].id)]
    assert nomes == ["Alimentação", "Alimentação", "Outros", "Alimentação"]
    manuais = [x.categoria_manual for x in lancs(db, casa["ana"].id)]
    assert manuais == [True, False, False, False]

    regras = ana.get("/api/regras").json()
    assert [(x["padrao"], x["modo"], x["origem"]) for x in regras] == [
        ("feira do joao", "igual", "usuario")
    ]


def test_regra_vale_para_o_proximo_extrato(db, casa):
    ana = logar(casa["novo_cliente"](), "ana@ex.com")
    importar(ana, CSV_FEIRA)
    lazer = casa["cats"][(S, "Lazer")]
    ana.patch(f"/api/lancamentos/{lancs(db, casa['ana'].id)[2].id}", json={"categoria_id": lazer})

    conta2 = ana.post("/api/contas", json={"nome": "Outro banco"}).json()["id"]
    ana.post(
        "/api/importacoes",
        data={"conta_id": str(conta2)},
        files={"arquivo": ("y.csv", b"Data,Valor,Descricao\n05/12/2026,-12.00,Banca de Jornal\n")},
    )
    assert nome_da(db, lancs(db, casa["ana"].id)[-1].categoria_id) == "Lazer"


def test_corrigir_de_novo_atualiza_a_regra(db, casa):
    ana = logar(casa["novo_cliente"](), "ana@ex.com")
    importar(ana, CSV_FEIRA)
    ids = [x.id for x in lancs(db, casa["ana"].id)]
    ana.patch(f"/api/lancamentos/{ids[0]}", json={"categoria_id": casa["cats"][(S, "Lazer")]})
    r = ana.patch(
        f"/api/lancamentos/{ids[1]}", json={"categoria_id": casa["cats"][(S, "Alimentação")]}
    )
    # ids[0] foi escolhido à mão e não muda; ids[3] segue a regra nova.
    assert r.json()["qtd_outros_atualizados"] == 1
    regras = ana.get("/api/regras").json()
    assert len(regras) == 1
    assert regras[0]["categoria_id"] == casa["cats"][(S, "Alimentação")]


def test_corrigir_sem_criar_regra(db, casa):
    ana = logar(casa["novo_cliente"](), "ana@ex.com")
    importar(ana, CSV_FEIRA)
    primeiro = lancs(db, casa["ana"].id)[0]
    r = ana.patch(
        f"/api/lancamentos/{primeiro.id}",
        json={"categoria_id": casa["cats"][(S, "Lazer")], "criar_regra": False},
    )
    assert r.json()["qtd_outros_atualizados"] == 0
    assert ana.get("/api/regras").json() == []


def test_regra_de_uma_pessoa_nao_vale_para_a_outra(db, casa):
    ana = logar(casa["novo_cliente"](), "ana@ex.com")
    importar(ana, CSV_FEIRA)
    ana.patch(
        f"/api/lancamentos/{lancs(db, casa['ana'].id)[0].id}",
        json={"categoria_id": casa["cats"][(S, "Alimentação")]},
    )
    bia = logar(casa["novo_cliente"](), "bia@ex.com")
    importar(bia, "01/10/2026,-40.00,FEIRA DO JOAO 009\n")
    bia_id = db.scalar(select(Usuario.id).where(Usuario.email == "bia@ex.com"))
    assert nome_da(db, lancs(db, bia_id)[0].categoria_id) == "Outros"
    assert bia.get("/api/regras").json() == []


def test_categoria_de_tipo_errado(db, casa):
    ana = logar(casa["novo_cliente"](), "ana@ex.com")
    importar(ana, CSV_FEIRA)
    r = ana.patch(
        f"/api/lancamentos/{lancs(db, casa['ana'].id)[0].id}",
        json={"categoria_id": casa["cats"][(E, "Salário")]},
    )
    assert r.status_code == 422
    assert r.json() == {"erro": "Escolha uma categoria de saída."}


def test_categoria_de_outro_lar_responde_404(db, casa):
    ana = logar(casa["novo_cliente"](), "ana@ex.com")
    importar(ana, CSV_FEIRA)
    de_outro_lar = db.scalar(
        select(Categoria.id).where(Categoria.lar_id != casa["lar"].id, Categoria.tipo == S)
    )
    r = ana.patch(
        f"/api/lancamentos/{lancs(db, casa['ana'].id)[0].id}", json={"categoria_id": de_outro_lar}
    )
    assert r.status_code == 404


@pytest.mark.parametrize("quem", ["bia@ex.com", "caio@ex.com"])
def test_lancamento_de_outra_pessoa_responde_404(db, casa, quem):
    ana = logar(casa["novo_cliente"](), "ana@ex.com")
    importar(ana, CSV_FEIRA)
    outro = logar(casa["novo_cliente"](), quem)
    primeiro = lancs(db, casa["ana"].id)[0]
    r = outro.patch(f"/api/lancamentos/{primeiro.id}", json={"categoria_id": primeiro.categoria_id})
    assert r.status_code == 404


def test_apagar_regra(db, casa):
    ana = logar(casa["novo_cliente"](), "ana@ex.com")
    importar(ana, CSV_FEIRA)
    ana.patch(
        f"/api/lancamentos/{lancs(db, casa['ana'].id)[0].id}",
        json={"categoria_id": casa["cats"][(S, "Lazer")]},
    )
    regra = ana.get("/api/regras").json()[0]["id"]

    bia = logar(casa["novo_cliente"](), "bia@ex.com")
    assert bia.delete(f"/api/regras/{regra}").status_code == 404
    assert ana.delete(f"/api/regras/{regra}").status_code == 204
    assert ana.get("/api/regras").json() == []


def test_regra_padrao_nao_pode_ser_apagada(db, casa):
    ana = logar(casa["novo_cliente"](), "ana@ex.com")
    padrao = db.scalar(select(RegraCategoria.id).where(RegraCategoria.origem == OrigemRegra.PADRAO))
    assert ana.delete(f"/api/regras/{padrao}").status_code == 404


# --- CLI ---


def test_cli_regras_padrao_em_lar_antigo(app, db, capsys):
    lar = criar_lar(db, "Antigo")
    db.query(RegraCategoria).filter(RegraCategoria.lar_id == lar.id).delete()
    db.commit()

    def contar():
        return db.scalar(
            select(func.count()).select_from(RegraCategoria).where(RegraCategoria.lar_id == lar.id)
        )

    assert contar() == 0
    assert cli(["regras-padrao", "--lar", str(lar.id)], engine=app.state.engine) == 0
    n = contar()
    assert n > 50
    assert cli(["regras-padrao", "--lar", str(lar.id)], engine=app.state.engine) == 0
    assert contar() == n
    assert "já tem" in capsys.readouterr().out
