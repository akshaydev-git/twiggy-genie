import httpx
from .test_mcp import live
from .test_chat import send
from backend.hinglish import normalize
from backend.planner import interpret


def login(client,budget=800,**prefs):
    token=client.post("/api/eval/token",json=dict(city="Bengaluru",diet="veg",budget=budget,
                      address="Private house",**prefs)).json()["token"]
    client.headers["Authorization"]="Bearer "+token


def test_group(live):
    with httpx.Client(base_url=live,trust_env=False) as owner, httpx.Client(base_url=live,trust_env=False) as friend:
        login(owner,allergens=["peanut"])
        login(friend,allergens=["gluten"])
        owner.post("/api/cart/items",json={"dish_id":"D0001"}).raise_for_status()
        old=owner.post("/api/cart/preview").json()["confirmation_id"]
        invite={"code":owner.post("/api/group").json()["code"]}
        assert owner.post("/api/orders",json=dict(confirmation_id=old)).status_code==409
        url="/api/group/visit"
        response=friend.post(url,json=invite)
        assert "Private house" not in response.text and "budget" not in response.text
        for blocked in ["D0002","D0003","D0010"]:
            assert blocked not in {dish["id"] for dish in response.json()["menu"]}
            assert friend.post(url,json=dict(invite,dish_id=blocked)).json()["detail"]=="DISH_UNAVAILABLE"
        assert friend.post(url,json=dict(invite,operation="remove")).status_code==422
        assert friend.post(url,json=dict(invite,dish_id="D9999")).status_code==409
        add=dict(invite,dish_id="D0001")
        assert friend.post(url,json=add).json()["total"]==686
        assert friend.post(url,json=add).status_code==409
        assert not friend.get("/api/cart").json()["items"]
        assert owner.post("/api/cart/preview").json()["total"]==686
        assert friend.post(url,json=add).status_code==410
        new=owner.post("/api/group").json()
        owner.delete("/api/group").raise_for_status()
        assert friend.post(url,json={"code":new["code"]}).status_code==410


def test_phrases():
    value,hindi=normalize("mujhe veg dosa 400 ke andar bina moongfali dikhao")
    rules=interpret(value)[1]
    assert hindi and rules["max_total"]==400 and "peanut" in rules["exclude_allergens"]
    assert normalize("haan mat karo")[0]=="no"
    assert normalize("dusra wala")[0]=="second"


def test_hinglish(live):
    with httpx.Client(base_url=live,trust_env=False,timeout=30) as client:
        login(client,budget=2000)
        assert not send(client,"haan")
        assert send(client,"ek dosa order karo")[-1]["name"]=="preview_order"
        assert send(client,"do kar do")[-1]["data"]["items"][0]["quantity"]==2
        assert not send(client,"nahi")
        assert send(client,"bill dikhao")[-1]["name"]=="preview_order"
        assert send(client,"haan")[-1]["data"]["status"]=="PLACED"
