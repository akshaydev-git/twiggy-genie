import httpx
from .test_chat import send
from .test_mcp import live


def test_memory_and_private_updates(live):
    with httpx.Client(base_url=live,trust_env=False,timeout=15) as client:
        def guest():
            key=client.post("/api/eval/token",json=dict(city="Bengaluru",diet="veg")).json()["token"]
            client.headers["Authorization"]="Bearer "+key
            return key
        buyer=guest()
        client.post("/api/cart/items",json={"dish_id":"D0010"}).raise_for_status()
        send(client,"checkout")
        order=send(client,"confirm")[-1]["data"]
        route="/api/orders/"+order["order_id"]
        with client.stream("GET",route+"/events") as stream:
            assert stream.headers["content-type"].startswith("text/event-stream")
            lines=stream.iter_lines()
            assert next(lines)=="event: status"
            data=next(lines)
            assert "PLACED" in data and "address" not in data
        guest()
        assert client.get(route+"/events").status_code==404
        assert not send(client,"my usual")
        client.headers["Authorization"]="Bearer "+buyer
        assert send(client,"my usual")[0]["name"]=="get_menu"
        assert client.get("/api/chat").json()["choices"][0]["id"]=="D0010"
        assert not client.get("/api/cart").json()["items"]
        client.patch("/api/profile",json={"allergens":["peanuts"]}).raise_for_status()
        send(client,"my usual")
        assert not client.get("/api/chat").json().get("choices")
        client.post(route+"/cancel").raise_for_status()
        assert "CANCELLED" in client.get(route+"/events").text
        client.patch("/api/profile",json={"allergens":[]}).raise_for_status()
        assert not send(client,"my usual")
