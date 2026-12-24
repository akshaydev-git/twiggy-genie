import asyncio
from httpx import AsyncClient, ASGITransport
from backend.main import app
from backend.catalogue import load
import pytest


def test_health():
    async def check():
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/healthz")
            assert response.status_code == 200
            assert response.json() == {"status": "ok"}

    asyncio.run(check())


def test_reject_modified_archive(tmp_path):
    path = tmp_path / "catalogue.zip"
    path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="checksum"):
        load(path)
