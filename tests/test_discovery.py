"""Check model search decisions against the real SDK and a disposable database."""
import asyncio
import json

import httpx
import pytest

from backend import planner
from backend.chat import local
from backend.client import connect
from .test_mcp import live


@pytest.mark.parametrize("text,diet,proposal",[
    ("get me a light jain lunch","jain",None),
    ("a Jain dinner","nonveg",{"query":"light dinner","cuisine":"Jain"}),
    ("chicken biryani for two","nonveg",{"cuisine":"North Indian","max_price":100,"max_eta_minutes":1}),
    ("two chicken biryanis please","nonveg",None),
])
def test_search_before_clarifying(live,monkeypatch,text,diet,proposal):
    async def provider(messages,tools):
        if proposal is None:
            return {"content":"What cuisine do you prefer?"}
        return {"tool_calls":[{"function":{"name":"search_restaurants",
                                            "arguments":json.dumps(proposal)}}]}
    monkeypatch.setattr(planner,"model_step",provider)
    async def check():
        profile=dict(city="Mumbai",diet=diet,budget=500,allergens=[])
        async with httpx.AsyncClient(base_url=live,trust_env=False) as client:
            auth=(await client.post("/api/eval/token",json=profile)).json()
            client.headers["Authorization"]="Bearer "+auth["token"]
            async with connect(live,client.headers["Authorization"]) as session:
                steps=[]
                async def call(name,**args):
                    steps.append(name)
                    result=await session.call_tool(name,args)
                    assert not result.isError
                    return result.structuredContent
                state={}
                answer=await planner.model_plan(text,[],profile,(await session.list_tools()).tools,
                                                call,state,discover=True)
                assert steps==["search_restaurants"]
                assert state["choices"] and "?" in answer
                assert not (await call("view_cart"))["items"]
                for dish in state["choices"]:
                    if "biryani" in text:
                        assert "Chicken Biryani" in dish["name"] and dish["price"]<=250
                    else:
                        assert dish["jain_friendly"] and dish["veg_type"]=="veg"
                assert "Confirm this order?" in await local("first",state,profile,call)
                cart=await call("view_cart")
                assert cart["items"][0]["quantity"]==(2 if "biryani" in text else 1)
                assert cart["total"]<=500
                assert (await client.get("/api/orders")).json()==[]
    asyncio.run(check())


@pytest.mark.parametrize("text",["something nice","make it two","remove the dosa","cancel my lunch"])
def test_no_search_for_ambiguous_requests_or_edits(text):
    assert not planner.discovery_request(text,planner.interpret(text)[0])


@pytest.mark.parametrize("text",["chicken biryani under 150","chicken biryani in 15 minutes",
                                 "chicken biryani for two no nuts","mild chicken biryani",
                                 "chicken biryani rated above 4","chicken biryani from Delhi"])
def test_preserve_explicit_filters(text):
    assert not planner.plain_dish_request(text,"chicken biryani")
