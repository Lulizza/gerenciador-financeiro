"""Criação de um lar com as categorias padrão.

As regras por palavra-chave entram na Fase 3 (categorização).
"""

from sqlalchemy.orm import Session

from app.models import Categoria, Lar, TipoLancamento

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
    return lar
