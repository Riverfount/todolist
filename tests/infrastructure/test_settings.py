"""Unit tests — infrastructure settings / get_database_url."""
import pytest

from infrastructure.config.settings import get_database_url


def test_get_database_url_converts_postgresql_scheme(monkeypatch):
    import infrastructure.config.settings as s
    monkeypatch.setattr(s.settings, "DATABASE_URL", "postgresql://user:pw@localhost/db")
    assert get_database_url() == "postgresql+asyncpg://user:pw@localhost/db"


def test_get_database_url_converts_postgres_scheme(monkeypatch):
    import infrastructure.config.settings as s
    monkeypatch.setattr(s.settings, "DATABASE_URL", "postgres://user:pw@localhost/db")
    assert get_database_url() == "postgresql+asyncpg://user:pw@localhost/db"


def test_get_database_url_leaves_asyncpg_scheme_unchanged(monkeypatch):
    import infrastructure.config.settings as s
    url = "postgresql+asyncpg://user:pw@localhost/db"
    monkeypatch.setattr(s.settings, "DATABASE_URL", url)
    assert get_database_url() == url
