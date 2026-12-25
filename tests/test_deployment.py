import pytest
from backend.db import database_url


@pytest.mark.parametrize("scheme",["postgres","postgresql","postgresql+psycopg"])
def test_managed_postgres(monkeypatch,scheme):
    monkeypatch.setenv("PUBLIC_HOST","example.test")
    monkeypatch.setenv("DATABASE_URL",scheme+"://db.example.test/app?sslmode=require")
    assert database_url()=="postgresql+psycopg://db.example.test/app?sslmode=require"


def test_public_database(monkeypatch):
    monkeypatch.setenv("PUBLIC_HOST","example.test")
    monkeypatch.delenv("DATABASE_URL",raising=False)
    with pytest.raises(RuntimeError,match="persistent PostgreSQL"):
        database_url()
