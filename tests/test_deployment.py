import pytest
from backend.db import database_url, public_hosts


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


def test_render_requires_persistent_storage(monkeypatch):
    monkeypatch.delenv("PUBLIC_HOST",raising=False)
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME","twiggy-example.onrender.com")
    monkeypatch.setenv("DATABASE_URL","sqlite:////app/state/twiggy.db")
    assert public_hosts()=={"twiggy-example.onrender.com"}
    with pytest.raises(RuntimeError,match="persistent PostgreSQL"):
        database_url()
    monkeypatch.setenv("PUBLIC_HOST","orders.example.org")
    assert public_hosts()=={"twiggy-example.onrender.com","orders.example.org"}
    monkeypatch.setenv("DATABASE_URL","postgresql://db.example.org/app?sslmode=require&channel_binding=require")
    assert database_url()=="postgresql+psycopg://db.example.org/app?sslmode=require&channel_binding=require"


def test_public_limits(monkeypatch):
    import asyncio
    from fastapi import HTTPException
    from backend import planner,limits
    clock=[10]
    monkeypatch.setattr(limits,"time",type("Clock",(),{"monotonic":lambda:clock[0]}))
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME","app.example.org")
    shared=limits.MinuteLimit(1)
    monkeypatch.setattr(limits,"auth_limit",shared)
    monkeypatch.setattr(planner,"model_limit",shared)
    limits.limit_auth()
    with pytest.raises(HTTPException) as failure:
        limits.limit_auth()
    assert failure.value.status_code==429
    with pytest.raises(planner.ProviderLimit):
        asyncio.run(planner.model_step([],[]))
    clock[0]+=60
    limits.limit_auth()
