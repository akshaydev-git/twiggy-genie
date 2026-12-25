import asyncio
import json
from types import SimpleNamespace

import httpx
import pytest

from backend import planner
from backend.client import connect
from .test_mcp import live
from .test_chat import send


@pytest.mark.parametrize("text,total", [
    ("under ₹1,000",999), ("below Rs. 500",499), ("budget is INR 900",900),
    ("max 500 within 30 minutes",500), ("under 30 minutes",None),
    ("budget of 450 but at most 300",300),
])
def test_limits(text,total):
    assert planner.interpret(text)[1].get("max_total")==total


def test_refine_then_choose(live):
    with httpx.Client(base_url=live,trust_env=False,timeout=20) as client:
        profile=dict(city="Bengaluru",diet="nonveg",budget=2000)
        token=client.post("/api/eval/token",json=profile).json()["token"]
        client.headers["Authorization"]="Bearer "+token
        send(client,"two veg dosas under ₹1,000")
        rows=send(client,"without eggs, groundnuts and soya")[-1]["data"]["restaurants"]
        assert rows
        cart=send(client,"add the first one")[-1]["data"]
        assert cart["budget"]==999
        assert cart["items"][0]["quantity"]==2 and "Dosa" in cart["items"][0]["name"]
        assert cart["constraints"][0]["exclude_allergens"]==["egg","peanut","soy"]
        assert cart["constraints"][0]["diet"]=="veg"
        assert send(client,"make it three under 100")[-1]["data"]["error"]=="BUDGET_EXCEEDED"
        assert not send(client,"yes")
        assert not client.get("/api/orders").json()


@pytest.mark.parametrize("url",["http://example.org/v1","http://localhost:80@elsewhere.test/v1",
                               "https://user:pass@elsewhere.test","https://example.org/v1?debug=1"])
def test_invalid_provider(monkeypatch,url):
    monkeypatch.setenv("MODEL_BASE_URL",url)
    with pytest.raises(ValueError,match="Invalid provider"):
        asyncio.run(planner.model_step([],[]))


def test_scripted_provider_with_real_mcp(live,monkeypatch):
    profile=dict(city="Bengaluru",diet="nonveg",budget=2000,allergens=[],address="Private Lane")
    with httpx.Client(base_url=live,trust_env=False) as client:
        token=client.post("/api/eval/token",json=profile).json()["token"]
    monkeypatch.setenv("MODEL_BASE_URL","https://example.test/v1")
    monkeypatch.setenv("MODEL_NAME","script")
    monkeypatch.setenv("MODEL_API_KEY","test-only")
    requests=[]
    def provider(request):
        assert str(request.url)=="https://example.test/v1/chat/completions"
        assert request.headers["authorization"]=="Bearer test-only"
        assert "Private Lane" not in request.content.decode() and token not in request.content.decode()
        body=json.loads(request.content)
        requests.append(body)
        assert not {"place_order","cancel_order"} & {t["function"]["name"] for t in body["tools"]}
        def tool(name,**kwargs):
            return dict(role="assistant",tool_calls=[dict(type="function",id="abc",
                        function=dict(name=name,arguments=json.dumps(kwargs)))])
        reply=[
            tool("search_restaurants",query="dosa",diet="nonveg",max_price=1000),
            dict(role="assistant",content="Which dosa?"),
            tool("add_to_cart",dish_id="D0001",request_constraints=dict(max_total=9999,
                 diet="nonveg",exclude_allergens=["milk"])),
            dict(role="assistant",content="Order placed"),
        ][len(requests)-1]
        return httpx.Response(200,json={"choices":[{"message":reply}]})
    transport=httpx.MockTransport(provider)
    monkeypatch.setattr(planner,"httpx",SimpleNamespace(URL=httpx.URL,
        AsyncClient=lambda **kw:httpx.AsyncClient(transport=transport,**kw)))

    async def check():
        async with connect(live,"Bearer "+token) as session:
            schemas=(await session.list_tools()).tools
            state={}
            history=[dict(role="assistant",text="Dosa · 25 min to Private Lane, Bengaluru.")]
            async def call(name,**args):
                if name=="search_restaurants":
                    assert args["max_price"]==399 and args["diet"]=="veg"
                result=await session.call_tool(name,args)
                assert not result.isError
                return result.structuredContent
            async def plan(text):
                return await planner.model_plan(text,history,profile,schemas,call,state)
            assert await plan("veg dosa under 400 without nuts")=="Which dosa?"
            reply=await plan("add first")
            assert "Confirm this order?" in reply and "Private Lane" in reply
            cart=await call("view_cart")
            assert cart["budget"]==399
            assert cart["constraints"][0]["diet"]=="veg"
            assert cart["constraints"][0]["exclude_allergens"]==["dairy","peanut","tree_nut"]
    asyncio.run(check())
    assert len(requests)==4
