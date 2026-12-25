from contextlib import asynccontextmanager
import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


@asynccontextmanager
async def connect(base,authorization):
    async with httpx.AsyncClient(headers={"Authorization":authorization},timeout=20,trust_env=False) as http:
        async with streamable_http_client(base+"/mcp",http_client=http) as (read,write,_):
            async with ClientSession(read,write) as session:
                await session.initialize()
                yield session
