"""Criação de um lar com as categorias e as regras padrão."""

from sqlalchemy.orm import Session

from app.models import Categoria, Lar, ModoRegra, OrigemRegra, RegraCategoria, TipoLancamento

# Cores do CONTEXTO.md, iguais nos dois temas.
CATEGORIAS_SAIDA: list[tuple[str, str]] = [
    ("Moradia", "#8571C8"),
    ("Alimentação", "#4F93AD"),
    ("Transporte", "#D7A158"),
    ("Lazer", "#C47DA3"),
    ("Assinaturas", "#93A85F"),
    ("Saúde", "#5FAA8C"),
    ("Outros", "#9A93A6"),
]

CATEGORIAS_ENTRADA: list[str] = [
    "Salário",
    "13º salário",
    "Freelance",
    "Pix recebido",
    "Outras entradas",
]

# Categoria das transferências entre as pessoas do lar, ignorada na visão conjunta.
# Sem cor definida no CONTEXTO.md por enquanto.
CATEGORIA_INTERNA = "Transferência entre nós"

# Para onde vai o que nenhuma regra reconhece.
PADRAO_SAIDA = "Outros"
PADRAO_ENTRADA = "Outras entradas"


# Regras padrão: palavras-chave (já normalizadas: minúsculas, sem acento) por categoria,
# separadas por "|". Casam no começo de uma palavra da descrição; a mais longa vence.
# Evite palavras curtas ou comuns demais: "gas" pegaria "gasolina", "mercado" pegaria
# "Mercado Pago", "amil" pegaria "Amilton".
REGRAS_SAIDA: dict[str, str] = {
    "Moradia": (
        "aluguel | condominio | iptu | enel | cemig | light servicos | copel | celesc | coelba"
        " | cpfl | energisa | equatorial | sabesp | copasa | cedae | sanepar | embasa | comgas"
        " | naturgy | conta de luz | conta de agua | vivo fibra | claro net | net servicos"
    ),
    "Alimentação": (
        "ifood | ifd* | uber eats | rappi | restaurante | lanchonete | padaria | panificadora"
        " | supermercado | mercadinho | mercearia | minimercado | carrefour | pao de acucar"
        " | assai | atacadao | hortifruti | acougue | pizzaria | burger king | mcdonalds"
        " | mc donalds | subway | starbucks | outback | habibs | cafeteria | zaffari"
    ),
    "Transporte": (
        "uber | 99app | 99 pop | 99 tecnologia | cabify | posto | combustivel | shell"
        " | ipiranga | petrobras | estacionamento | sem parar | conectcar | veloe | pedagio"
        " | metrorio | metro sao paulo | bilhete unico | cptm | onibus | detran | ipva | oficina"
    ),
    "Lazer": (
        "cinema | cinemark | kinoplex | ingresso | sympla | eventim | steam | playstation"
        " | nintendo | teatro | airbnb | booking | hotel | livraria"
    ),
    "Assinaturas": (
        "netflix | spotify | disney | hbo | amazon prime | prime video | youtube premium"
        " | google one | icloud | apple.com/bill | deezer | globoplay | paramount | crunchyroll"
        " | chatgpt | openai | adobe | microsoft 365 | xbox game pass | audible"
        " | kindle unlimited"
    ),
    "Saúde": (
        "farmacia | drogaria | droga raia | drogasil | pague menos | panvel | hospital | clinica"
        " | laboratorio | unimed | amil assistencia | hapvida | bradesco saude"
        " | sulamerica saude | dentista | odonto | psicolog | smart fit | smartfit | academia"
    ),
}
REGRAS_ENTRADA: dict[str, str] = {
    "Salário": "salario | folha de pagamento | proventos | remuneracao | pagto salario",
    "13º salário": "13o salario | 13 salario | decimo terceiro | adiant 13",
    "Freelance": "freelance | freela | honorarios",
    "Pix recebido": (
        "pix recebido | transferencia recebida | recebimento pix | pix receb | ted recebida"
        " | doc recebido"
    ),
}


def padroes(lista: str) -> list[str]:
    return [p.strip() for p in lista.split("|") if p.strip()]


def criar_regras_padrao(db: Session, lar_id: int, categorias: list[Categoria]) -> None:
    por_nome = {(c.tipo, c.nome): c.id for c in categorias}
    for tipo, regras in (
        (TipoLancamento.SAIDA, REGRAS_SAIDA),
        (TipoLancamento.ENTRADA, REGRAS_ENTRADA),
    ):
        for nome, lista in regras.items():
            db.add_all(
                RegraCategoria(
                    lar_id=lar_id,
                    padrao=p,
                    modo=ModoRegra.CONTEM,
                    tipo=tipo,
                    categoria_id=por_nome[(tipo, nome)],
                    origem=OrigemRegra.PADRAO,
                )
                for p in padroes(lista)
            )


def criar_lar(db: Session, nome: str) -> Lar:
    lar = Lar(nome=nome)
    db.add(lar)
    db.flush()

    categorias = [
        Categoria(lar_id=lar.id, nome=n, tipo=TipoLancamento.SAIDA, cor=cor, sistema=True)
        for n, cor in CATEGORIAS_SAIDA
    ]
    categorias += [
        Categoria(lar_id=lar.id, nome=n, tipo=TipoLancamento.ENTRADA, sistema=True)
        for n in CATEGORIAS_ENTRADA
    ]
    categorias += [
        Categoria(lar_id=lar.id, nome=CATEGORIA_INTERNA, tipo=t, sistema=True, interna=True)
        for t in TipoLancamento
    ]
    db.add_all(categorias)
    db.flush()
    criar_regras_padrao(db, lar.id, categorias)
    db.flush()
    return lar
