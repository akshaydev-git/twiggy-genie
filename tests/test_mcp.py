import asyncio
import os
import socket
import subprocess
import sys
import time
import httpx
import pytest
from backend.client import connect


@pytest.fixture(scope="session")
def live(tmp_path_factory):
    env=dict(os.environ,DATABASE_URL="sqlite:///"+str(tmp_path_factory.mktemp("live")/"test.db"),
             MODEL_API_KEY="",MODEL_NAME="")
    subprocess.run([sys.executable,"-m","backend.seed"],env=env,check=True)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port=str(sock.getsockname()[1])
    base="http://127.0.0.1:"+port
    env["INTERNAL_URL"]=base
    proc=subprocess.Popen([sys.executable,"-m","uvicorn","backend.main:app","--port",port,
                           "--log-level","warning"],env=env)
    try:
        with httpx.Client(trust_env=False) as client:
            for _ in range(60):
                if proc.poll() is not None:
                    raise RuntimeError("Server failed")
                try:
                    if client.get(base+"/healthz",timeout=.4).is_success:
                        break
                except httpx.TransportError:
                    time.sleep(.1)
        yield base
    finally:
        proc.terminate()
        proc.wait()


def test_protocol(live):
    async def check():
        async with httpx.AsyncClient(base_url=live,trust_env=False) as c:
            assert (await c.post("/mcp")).status_code==401
            a,b=["Bearer "+(await c.post("/api/eval/token",json=dict(city="Bengaluru",
                 diet="veg",allergens=["peanuts"],budget=500))).json()["token"] for _ in range(2)]
        async with connect(live,a) as session,connect(live,b) as other:
            schemas=(await session.list_tools()).tools
            assert len(schemas)==8 and all(s.outputSchema for s in schemas)
            outputs={s.name:s.outputSchema["properties"] for s in schemas}
            for name,field in zip(("search_restaurants","get_menu","add_to_cart","view_cart",
                                  "preview_order","place_order","track_order","cancel_order"),
                                 ("restaurants","items","total","cart_version",
                                  "confirmation_id","order_id","status","can_cancel")):
                assert field in outputs[name] and "error" in outputs[name]
            async def call(name,**kw):
                result=await session.call_tool(name,kw)
                assert not result.isError, result.content
                return result.structuredContent
            result=await call("search_restaurants")
            assert result["restaurants"] and "description" not in str(result)
            assert (await call("get_menu",restaurant_id="R001"))["items"]
            assert (await call("add_to_cart",dish_id="D0010"))["error"]=="ALLERGEN_BLOCKED"
            assert (await call("add_to_cart",dish_id="D0001"))["total"]==343
            assert (await other.call_tool("view_cart",{})).structuredContent["total"]==0
            assert (await call("place_order",confirmation_id="wrong"))["error"]
            key=(await call("preview_order"))["confirmation_id"]
            oid=(await call("place_order",confirmation_id=key))["order_id"]
            assert (await call("track_order",order_id=oid))["status"]=="PLACED"
            assert (await call("cancel_order",order_id=oid))["status"]=="CANCELLED"
    asyncio.run(check())
