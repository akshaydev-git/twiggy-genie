"""Verify substitutions against real menu data, including selection and checkout."""
import asyncio
import json

import httpx
import pytest

from backend import planner
from backend.chat import local
from backend.client import connect
from .test_mcp import live


@pytest.mark.parametrize("dish,allergy,proposal",[
    ("egg fried rice","egg","fried rice"),
    ("prawn curry","shellfish","curry"),
    ("crab masala","shellfish","masala"),
    ("paneer biryani","dairy","biryani"),
    ("peanut chikki","peanut",None),
])
def test_restricted_dish_requires_new_selection(live,monkeypatch,dish,allergy,proposal):
    profile=dict(city="Bengaluru",diet="nonveg",budget=1000,allergens=[allergy])

    async def provider(messages,tools):
        assert allergy in messages[0]["content"]
        if proposal is None:
            return {"content":"Would you prefer something else?"}
        args=dict(query=proposal,max_price=999,exclude_allergens=["soy"])
        return {"tool_calls":[{"function":{"name":"search_restaurants",
                                            "arguments":json.dumps(args)}}]}

    monkeypatch.setattr(planner,"model_step",provider)
    async def check():
        async with httpx.AsyncClient(base_url=live,trust_env=False) as client:
            token=(await client.post("/api/eval/token",json=profile)).json()["token"]
            client.headers["Authorization"]="Bearer "+token
            async with connect(live,"Bearer "+token) as session:
                calls=[]
                async def call(name,**args):
                    calls.append(name)
                    result=await session.call_tool(name,args)
                    assert not result.isError
                    return result.structuredContent
                state={}
                reply=await planner.model_plan("order two "+dish+" under 800",[],profile,
                    (await session.list_tools()).tools,call,state,discover=True)
                assert allergy in reply and "?" in reply
                assert 1<=len(calls)<=3 and set(calls)=={"search_restaurants"}
                assert (await call("view_cart"))["items"]==[]
                choices=state["choices"]
                assert 1<=len(choices)<=3
                for item in choices:
                    assert item["name"] in reply and item["price"]*2<800
                    assert allergy not in item["allergens"]
                    if proposal:
                        assert "soy" not in item["allergens"]
                answer=await local("first",state,profile,call)
                assert "Confirm this order?" in answer
                cart=await call("view_cart")
                assert cart["items"][0]["id"]==choices[0]["id"]
                assert cart["items"][0]["quantity"]==2
                assert cart["budget"]==799
                assert (await client.get("/api/orders")).json()==[]
    asyncio.run(check())


def test_empty_alternatives_preserve_stricter_request(monkeypatch):
    async def provider(*args):
        return {"content":"I could not offer that."}
    monkeypatch.setattr(planner,"model_step",provider)
    async def call(name,**args):
        assert name=="search_restaurants"
        assert args["max_price"]==49 and args["diet"]=="jain"
        assert "egg" in args["exclude_allergens"]
        return {"restaurants":[]}
    async def check():
        from types import SimpleNamespace
        search=SimpleNamespace(name="search_restaurants",description="",inputSchema={})
        state={}
        profile=dict(city="Pune",diet="nonveg",allergens=[],budget=500)
        answer=await planner.model_plan("jain egg fried rice under 50 without eggs",[],
                                        profile,[search],call,state,discover=True)
        assert "egg restriction" in answer and "₹49" in answer
        assert not state.get("choices")
    asyncio.run(check())


@pytest.mark.parametrize("phrase",["veggie burger","egg-free rice","no eggs","eggless brownie"])
def test_egg_substrings_do_not_trigger_conflict(phrase):
    filters,rules,_=planner.interpret(phrase)
    assert not planner.named_conflict(filters.get("query",""),{"allergens":["egg"]},rules)
