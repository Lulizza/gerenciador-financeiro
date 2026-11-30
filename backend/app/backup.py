"""Backup do banco SQLite, consistente mesmo com o app no ar.

uv run python -m app.backup --destino /dados/backups --manter 30

Usa a API de backup do SQLite (copia página a página dentro de uma transação de
leitura), então o arquivo sai íntegro mesmo com gravações acontecendo. Guarda um
arquivo por dia e apaga os mais antigos que `--manter` dias.
"""

import argparse
import sqlite3
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy.engine import make_url

from app.config import get_settings

PREFIXO = "fluxo-"


def caminho_sqlite(database_url: str) -> Path:
    url = make_url(database_url)
    if url.get_backend_name() != "sqlite" or not url.database or url.database == ":memory:":
        raise ValueError("Backup automático só para SQLite em arquivo.")
    return Path(url.database)


def fazer_backup(origem: Path, destino: Path, manter_dias: int, agora: datetime) -> Path:
    destino.mkdir(parents=True, exist_ok=True)
    arquivo = destino / f"{PREFIXO}{agora:%Y-%m-%d}.db"
    temporario = arquivo.with_suffix(".tmp")

    with sqlite3.connect(origem) as fonte, sqlite3.connect(temporario) as copia:
        fonte.backup(copia)
        if copia.execute("PRAGMA integrity_check").fetchone() != ("ok",):
            raise RuntimeError("Backup corrompido: integrity_check falhou.")
    temporario.replace(arquivo)  # troca atômica: nunca fica um backup pela metade

    limite = (agora - timedelta(days=manter_dias)).date()
    for antigo in destino.glob(f"{PREFIXO}*.db"):
        try:
            dia = datetime.strptime(antigo.stem.removeprefix(PREFIXO), "%Y-%m-%d").date()
        except ValueError:
            continue
        if dia < limite:
            antigo.unlink()
    return arquivo


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m app.backup", description=__doc__)
    p.add_argument("--destino", type=Path, required=True)
    p.add_argument("--manter", type=int, default=30, help="dias de backups guardados")
    args = p.parse_args(argv)
    try:
        origem = caminho_sqlite(get_settings().database_url)
        arquivo = fazer_backup(origem, args.destino, args.manter, datetime.now(UTC))
    except (ValueError, RuntimeError, sqlite3.Error) as exc:
        print(f"Erro no backup: {exc}", file=sys.stderr)
        return 1
    print(f"Backup salvo em {arquivo}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
