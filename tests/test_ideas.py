import httpx
from backend.identity import CENTRES
from .test_mcp import live
from .test_chat import send


def test_ideas(live):
    with httpx.Client(base_url=live,trust_env=False,timeout=30) as client:
        for city in CENTRES:
            profile=dict(city=city,budget=500,diet="veg",allergens=["peanut"])
            token=client.post("/api/eval/token",json=profile).raise_for_status().json()["token"]
            client.headers["Authorization"]="Bearer "+token
            choices=client.get("/api/ideas?hour=9").raise_for_status().json()
            assert len({d["name"] for d in choices})==4
            for d in choices:
                result=client.post("/api/chat",json=dict(text="How much?",idea_id=d["id"]))
                assert "event: error" not in result.text
                state=client.get("/api/chat").json()
                item=state["choices"][0]
                assert item["id"]==d["id"] and item["price"]==d["price"]<=500
                assert item["veg_type"]=="veg" and "peanut" not in item["allergens"]
                assert state["history"][-1]["trace"]==[{"name":"get_menu","error":None}]
            assert not client.get("/api/cart").json()["items"]
        assert send(client,"first")[-1]["name"]=="preview_order"
        cart=client.get("/api/cart").json()
        assert cart["items"][0]["id"]==d["id"]
        assert all(extra["price"]<=500-cart["total"] for extra in client.get("/api/ideas?hour=16").json())
        client.patch("/api/profile",json={"budget":1}).raise_for_status()
        assert client.get("/api/ideas?hour=18").json()==[]
        client.post("/api/chat",json=dict(text="How much?",idea_id=d["id"])).raise_for_status()
        assert not client.get("/api/chat").json().get("choices")
        assert not client.get("/api/orders").json()
