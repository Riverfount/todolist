"""Database fixtures for infrastructure integration tests."""
import asyncio
import os
import tempfile

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from infrastructure.database.models.orm import Base

_DB_PATH = os.path.join(tempfile.gettempdir(), "todolist_test.db")
TEST_DB_URL = f"sqlite+aiosqlite:///{_DB_PATH}"


@pytest.fixture(scope="session", autouse=True)
def _create_schema():
    """Create all tables once for the entire test session."""
    if os.path.exists(_DB_PATH):
        os.unlink(_DB_PATH)

    async def _setup():
        engine = create_async_engine(TEST_DB_URL)
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        await engine.dispose()

    asyncio.run(_setup())
    yield
    if os.path.exists(_DB_PATH):
        os.unlink(_DB_PATH)


@pytest.fixture
async def db_session():
    """Per-test async session. Truncates all tables before yielding."""
    engine = create_async_engine(TEST_DB_URL)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async with factory() as sess:
        for table in reversed(Base.metadata.sorted_tables):
            await sess.execute(table.delete())
        await sess.commit()

    async with factory() as session:
        yield session

    await engine.dispose()
