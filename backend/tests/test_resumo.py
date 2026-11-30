"""Resumo do mês, lista de meses e lançamentos."""

import pytest

from app.seed import criar_lar
from tests.conftest import criar_usuario, logar

SETEMBRO = "05/09/2026,3000.00,PAGTO SALARIO ACME\n10/09/2026,-1000.00,ALUGUEL SETEMBRO\n"
OUTUBRO = (
    "05/10/2026,3000.00,PAGTO SALARIO ACME\n"
    "06/10/2026,500.00,PIX RECEBIDO FULANO\n"
    "07/10/2026,-1000.00,ALUGUEL OUTUBRO\n"
    "12/10/2026,-150.00,SUPERMERCADO BOM\n"
    "20/10/2026,-50.00,IFOOD *RESTAURANTE\n"
    "25/10/2026,-300.00,LOJA QUALQUER\n"
)
DEZEMBRO = "03/12/2026,-10.00,BANCA\n"


@pytest.fixture
def ana(db, novo_cliente):
    lar = criar_lar(db, "Casa")
    db.commit()
    criar_usuario(db, lar.id, "ana@ex.com")
    criar_usuario(db, lar.id, "bia@ex.com")
    c = logar(novo_cliente(), "ana@ex.com")
    conta = c.post("/api/contas", json={"nome": "Banco"}).json()["id"]
    for csv_ in (SETEMBRO, OUTUBRO, DEZEMBRO):
        r = c.post(
            "/api/importacoes",
            data={"conta_id": str(conta)},
            files={"arquivo": ("x.csv", ("Data,Valor,Descricao\n" + csv_).encode())},
        )
        assert r.status_code == 201, r.text
    return c


def test_lista_de_meses(ana):
    assert ana.get("/api/meses").json() == [
        {
            "ano_mes": "2026-12",
            "saldo": "-10.00",
            "total_entradas": "0.00",
            "total_saidas": "10.00",
            "qtd_lancamentos": 1,
        },
        {
            "ano_mes": "2026-10",
            "saldo": "2000.00",
            "total_entradas": "3500.00",
            "total_saidas": "1500.00",
            "qtd_lancamentos": 6,
        },
        {
            "ano_mes": "2026-09",
            "saldo": "2000.00",
            "total_entradas": "3000.00",
            "total_saidas": "1000.00",
            "qtd_lancamentos": 2,
        },
    ]


def test_resumo_do_mes(ana):
    r = ana.get("/api/meses/2026-10")
    assert r.status_code == 200, r.text
    res = r.json()
    assert res["saldo"] == "2000.00"
    assert res["entradas"] == {"total": "3500.00", "qtd": 2}
    assert res["saidas"] == {"total": "1500.00", "qtd": 4}
    assert res["diferenca_mes_anterior"] == "0.00"  # 2000 em setembro e em outubro

    saidas = [(c["nome"], c["total"], c["porcentagem"]) for c in res["saidas_por_categoria"]]
    assert saidas == [
        ("Moradia", "1000.00", 66.7),
        ("Outros", "300.00", 20.0),
        ("Alimentação", "200.00", 13.3),
    ]
    assert res["saidas_por_categoria"][0]["cor"] == "#8571C8"
    assert res["saidas_por_categoria"][2]["qtd"] == 2
    entradas = [(c["nome"], c["porcentagem"]) for c in res["entradas_por_categoria"]]
    assert entradas == [("Salário", 85.7), ("Pix recebido", 14.3)]
    assert res["maior_gasto"]["nome"] == "Moradia"

    # Novembro não existe: as setas pulam para o mês vizinho que existe.
    assert (res["mes_anterior"], res["mes_seguinte"]) == ("2026-09", "2026-12")


def test_pontas_e_mes_anterior_inexistente(ana):
    set_ = ana.get("/api/meses/2026-09").json()
    assert set_["mes_anterior"] is None
    assert set_["diferenca_mes_anterior"] is None

    dez = ana.get("/api/meses/2026-12").json()
    assert dez["mes_seguinte"] is None
    assert dez["diferenca_mes_anterior"] is None  # novembro não existe
    assert dez["entradas"] == {"total": "0.00", "qtd": 0}
    assert dez["entradas_por_categoria"] == []


def test_lancamentos_do_mes(ana):
    todos = ana.get("/api/meses/2026-10/lancamentos").json()
    assert todos["tipo"] is None
    assert [x["data"] for x in todos["lancamentos"]] == [
        "2026-10-25",
        "2026-10-20",
        "2026-10-12",
        "2026-10-07",
        "2026-10-06",
        "2026-10-05",
    ]
    primeiro = todos["lancamentos"][0]
    assert (primeiro["descricao"], primeiro["valor"], primeiro["tipo"]) == (
        "LOJA QUALQUER",
        "300.00",
        "saida",
    )

    entradas = ana.get("/api/meses/2026-10/lancamentos?tipo=entrada").json()
    assert [x["valor"] for x in entradas["lancamentos"]] == ["500.00", "3000.00"]
    assert len(ana.get("/api/meses/2026-10/lancamentos?tipo=saida").json()["lancamentos"]) == 4


def test_correcao_muda_o_resumo(ana):
    loja = ana.get("/api/meses/2026-10/lancamentos?tipo=saida").json()["lancamentos"][0]
    lazer = next(c["id"] for c in ana.get("/api/categorias").json() if c["nome"] == "Lazer")
    ana.patch(f"/api/lancamentos/{loja['id']}", json={"categoria_id": lazer})
    nomes = [c["nome"] for c in ana.get("/api/meses/2026-10").json()["saidas_por_categoria"]]
    assert nomes == ["Moradia", "Lazer", "Alimentação"]


@pytest.mark.parametrize("url", ["/api/meses/2026-11", "/api/meses/2026-11/lancamentos"])
def test_mes_inexistente(ana, url):
    r = ana.get(url)
    assert r.status_code == 404
    assert r.json() == {"erro": "Mês não encontrado."}


@pytest.mark.parametrize("ano_mes", ["2026-13", "2026-1", "26-10", "abc", "2026-00"])
def test_ano_mes_invalido(ana, ano_mes):
    assert ana.get(f"/api/meses/{ano_mes}").status_code == 422


def test_tipo_invalido(ana):
    assert ana.get("/api/meses/2026-10/lancamentos?tipo=xyz").status_code == 422


def test_outra_pessoa_nao_ve_os_meses(ana, novo_cliente):
    bia = logar(novo_cliente(), "bia@ex.com")
    assert bia.get("/api/meses").json() == []
    assert bia.get("/api/meses/2026-10").status_code == 404
    assert bia.get("/api/meses/2026-10/lancamentos").status_code == 404


def test_sem_login(ana, novo_cliente):
    assert novo_cliente().get("/api/meses").status_code == 401
