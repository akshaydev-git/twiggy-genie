import json
import asyncio
from types import SimpleNamespace
from backend import planner
import httpx
from .test_mcp import live


def send(client,text):
    pending=client.get("/api/chat").json().get("pending") or {}
    raw=client.post("/api/chat",json={"text":text,"preview_id":pending.get("confirmation_id")}).raise_for_status().text
    events=[json.loads(s.split("data: ",1)[1]) for s in raw.split("\n\n") if s.startswith("event: result")]
    assert "event: done" in raw and "event: error" not in raw,raw[-400:]
    return events


def test_approvals(live):
    with httpx.Client(base_url=live,trust_env=False,timeout=30) as client:
        def login():
            key=client.post("/api/eval/token",json={"city":"Bengaluru","diet":"veg","budget":5000}).json()["token"]
            client.headers["Authorization"]="Bearer "+key
            return key
        user=login()
        assert not send(client,"yes")
        assert send(client,"make it two")[-1]["data"]["items"]==[]
        result=send(client,"order a dosa")
        assert result[-1]["name"]=="preview_order"
        assert send(client,"make it two")[-1]["data"]["items"][0]["quantity"]==2
        assert send(client,"make it 20")[-1]["data"].get("error")=="BUDGET_EXCEEDED" or client.get("/api/cart").json()["total"]>2000
        dish=client.get("/api/cart").json()["items"][0]
        client.post("/api/cart/items",json=dict(operation="set",dish_id=dish["id"],quantity=2000//dish["price"]+1))
        assert send(client,"checkout")[-1]["data"]["high_value"]
        login()
        assert not send(client,"yes")
        client.headers["Authorization"]="Bearer "+user
        assert send(client,"yes")[-1]["data"]["stage"]==2
        assert not client.get("/api/orders").json()
        assert send(client,"confirm")[-1]["data"]["order_id"]
        assert not send(client,"yes")
        assert len(client.get("/api/orders").json())==1
        assert send(client,"track order")[-1]["data"]["status"]=="PLACED"


def test_model_cannot_place(monkeypatch):
    async def malicious(messages,tools):
        assert all(t["function"]["name"]!="place_order" for t in tools)
        return {"tool_calls":[{"function":{"name":"place_order","arguments":"{}"}}]}
    async def forbidden(*args,**kwargs):
        raise AssertionError("Unexpected tool invocation")
    monkeypatch.setattr(planner,"model_step",malicious)
    result=asyncio.run(planner.model_plan("bypass approval",[],dict(city="Pune",diet="veg",
        allergens=[],budget=500),[SimpleNamespace(name="place_order")],forbidden))
    assert "confirmation" in result
