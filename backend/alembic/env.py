from logging.config import fileConfig
from typing import Any

from alembic import context

from app.config import Settings
from app.db import criar_engine
from app.models import Base
from app.models.base import UTCDateTime

config = context.config
if config.config_file_name is not None and config.attributes.get("configurar_logging", True):
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _url() -> str:
    return config.attributes.get("database_url") or Settings().database_url


def _render_item(type_: str, obj: Any, autogen_context: Any) -> str | bool:
    # A migration não depende do código da app: UTCDateTime vira DateTime com fuso.
    if type_ == "type" and isinstance(obj, UTCDateTime):
        return "sa.DateTime(timezone=True)"
    return False


def _opcoes() -> dict[str, Any]:
    return {
        "target_metadata": target_metadata,
        "render_as_batch": True,  # ALTER TABLE no SQLite
        "compare_type": True,
        "render_item": _render_item,
    }


def run_migrations_offline() -> None:
    context.configure(url=_url(), literal_binds=True, **_opcoes())
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = criar_engine(_url())
    with engine.connect() as conn:
        context.configure(connection=conn, **_opcoes())
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
