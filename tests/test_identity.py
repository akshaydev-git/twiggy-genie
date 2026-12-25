import asyncio
from httpx import ASGITransport, AsyncClient
from backend.main import app
from backend.search import Filters, violation
from backend.identity import sessions
from sqlalchemy import select

P = dict(city="Bengaluru",diet="veg",allergens=["peanuts"],budget=500)


def test_isolation(db):
    async def check():
        async with AsyncClient(transport=ASGITransport(app=app),base_url="http://test/api/") as c:
            assert (await c.get("profile")).status_code==401
            assert (await c.post("eval/token",json=dict(P,allergens=["unknown"]))).status_code==422
            a,b = [(await c.post("eval/token",json=P)).json() for _ in range(2)]
            assert set(a)=={"token"} and a!=b
            with db.connect() as conn:
                rows = conn.execute(select(sessions)).all()
                assert rows[0].owner!=rows[1].owner and a["token"]!=rows[0].digest
            c.headers["Authorization"]="Bearer "+a["token"]
            assert (await c.patch("profile",json={"budget":200})).json()["budget"]==200
            c.headers["Authorization"]="Bearer "+b["token"]
            profile=(await c.get("profile")).json()
            assert profile["budget"]==500 and profile["allergens"]==["peanut"]
            places=(await c.get("restaurants?diet=nonveg&max_price=400&max_eta_minutes=55")).json()
            assert places and "description" not in places[0]
            expanded=(await c.get("explore?limit=20&query=idli")).json()
            assert expanded and all("description" not in r for r in expanded)
            for r in expanded:
                menu=(await c.get(f"restaurants/{r['id']}/menu?limit=25&query=idli")).json()
                assert menu==r["items"]
            assert len((await c.get("explore")).json()[0]["items"])>3
            assert all(len(r["items"])<=3 for r in places)
            for place in places:
                assert place["is_open"] and place["city"]=="Bengaluru"
                for dish in place["items"]:
                    assert dish["price"]<=400 and dish["eta_minutes"]<=55
                    assert dish["veg_type"]=="veg" and "peanut" not in dish["allergens"]
            assert (await c.get("restaurants/R001/menu")).json()
            assert (await c.get("restaurants/R013/menu")).json()==[]
            assert (await c.get("restaurants?city=Pune")).json()==[]
            await c.post("auth/logout")
            assert (await c.get("profile")).status_code==401
            login={"email":"demo@example.test","password":"sample-only"}
            assert (await c.post("auth/signup",json=dict(login,profile=P))).status_code==200
            assert (await c.post("auth/login",json=login)).json()["token"]
            assert (await c.post("auth/login",json=dict(login,password="incorrect"))).status_code==401
    asyncio.run(check())


def test_fail_closed():
    assert violation(P,{"veg_type":"veg"},Filters())=="ALLERGEN_BLOCKED"
    assert violation(P,{"allergens":[]},Filters())=="DIET_BLOCKED"
    assert violation(dict(P,diet="jain"),{"allergens":[],"veg_type":"veg"},Filters())=="DIET_BLOCKED"
