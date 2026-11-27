from collections.abc import Iterator

import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.db import criar_engine
from app.models import Base


@pytest.fixture
def db() -> Iterator[Session]:
    engine = criar_engine("sqlite://")
    Base.metadata.create_all(engine)
    with sessionmaker(engine, expire_on_commit=False)() as s:
        yield s
    engine.dispose()
