import subprocess
import sys
import httpx
import pytest
from .test_mcp import live
from .test_chat import send


@pytest.fixture
def buyer(live):
    with httpx.Client(base_url=live,trust_env=False,timeout=30) as client:
        data=client.post("/api/eval/token",json=dict(city="Bengaluru",diet="veg",budget=5000)).json()
        client.headers["Authorization"]="Bearer "+data["token"]
        for dish in ("D0001","D0005"):
            client.post("/api/cart/items",json={"dish_id":dish}).raise_for_status()
        yield client


def test_disambiguate(buyer):
    assert [e["name"] for e in send(buyer,"make it two")]==["view_cart"]
    cart=send(buyer,"second")[-1]["data"]
    assert [i["quantity"] for i in cart["items"]]==[1,2]
    send(buyer,"change the idli")
    assert "How many" in buyer.get("/api/chat").json()["history"][-1]["text"]
    assert send(buyer,"three")[-1]["data"]["items"][1]["quantity"]==3


def test_stale_turn(buyer):
    send(buyer,"remove one")
    buyer.post("/api/cart/items",json={"dish_id":"D0001"})
    assert not any(e["name"]=="add_to_cart" for e in send(buyer,"first"))
    first=send(buyer,"preview")[-1]["data"]
    second=send(buyer,"preview")[-1]["data"]
    for key in (None,first["confirmation_id"]):
        buyer.post("/api/chat",json=dict(text="yes",preview_id=key)).raise_for_status()
        assert not buyer.get("/api/orders").json()
    assert first["confirmation_id"]!=second["confirmation_id"]
    assert send(buyer,"yes")[-1]["data"]["status"]=="PLACED"


@pytest.mark.parametrize("answers,expected",[("YES\nNO\n","Stopped without placing"),
                                             ("YES\nYES\nCANCEL\n","CANCELLED")])
def test_separate_process(live,answers,expected):
    result=subprocess.run([sys.executable,"scripts/mcp_demo.py","--base",live,"--high-value"],
                          input=answers,text=True,capture_output=True,timeout=45)
    assert result.returncode==0,result.stderr
    assert expected in result.stdout
    assert "Approval 2 of 2" in result.stdout
