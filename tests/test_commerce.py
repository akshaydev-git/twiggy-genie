from concurrent.futures import ThreadPoolExecutor
from fastapi import HTTPException
import pytest
from backend.commerce import transact, Edit, Rules
from backend.identity import Profile, register, authenticate, users
from backend.db import dishes


def account(budget=500):
    token = register(Profile(city="Bengaluru",diet="veg",allergens=["peanuts"],budget=budget))
    return authenticate("Bearer "+token["token"])


def test_policies_and_swap(db):
    uid = account()
    def edit(key, **kwargs):
        return transact(db,uid,"add_to_cart",Edit(dish_id=key,**kwargs))
    for key,error in [("D0002","DIET_BLOCKED"),("D0010","ALLERGEN_BLOCKED"),
                      ("D0301","RESTAURANT_CLOSED"),("missing","INVALID_DISH")]:
        with pytest.raises(HTTPException,match=error):
            edit(key)
    assert edit("D0001")["total"]==343
    with pytest.raises(HTTPException,match="BUDGET"):
        edit("D0001")
    with pytest.raises(HTTPException,match="ALLERGEN"):
        edit("D0001",operation="swap",replacement_id="D0010")
    assert edit("D0001",operation="swap",replacement_id="D0005")["total"]==286
    assert edit("D0005",operation="remove")["total"]==0
    with pytest.raises(HTTPException,match="BUDGET"):
        edit("D0001",request_constraints=Rules(max_total=300))


def test_binding_and_expiry(db,monkeypatch):
    a,b=account(),account()
    def preview():
        return transact(db,a,"preview_order")["confirmation_id"]
    def reject(uid,key,reason):
        with pytest.raises(HTTPException,match=reason):
            transact(db,uid,"place_order",key)
    transact(db,a,"add_to_cart",Edit(dish_id="D0001"))
    key=preview()
    reject(b,key,"INVALID")
    transact(db,a,"add_to_cart",Edit(dish_id="D0001",operation="set"))
    reject(a,key,"INVALID")
    key=preview()
    with db.begin() as conn:
        conn.execute(users.update().where(users.c.id==a).values(version=2))
    reject(a,key,"CHANGED")
    key=preview()
    with db.begin() as conn:
        conn.execute(dishes.update().where(dishes.c.id=="D0001").values(price=345))
    reject(a,key,"CHANGED")
    key=preview()
    monkeypatch.setattr("backend.commerce.time.time",lambda: 4000000000)
    reject(a,key,"EXPIRED")


def test_high_value_concurrent_confirmation(db):
    a=account(5000)
    transact(db,a,"add_to_cart",Edit(dish_id="D0001",quantity=6))
    first=transact(db,a,"preview_order")
    second=transact(db,a,"place_order",first["confirmation_id"])
    assert second["stage"]==2 and first["confirmation_id"]!=second["confirmation_id"]
    assert transact(db,a,"history")==[]
    def confirm(_):
        try:
            return transact(db,a,"place_order",second["confirmation_id"])["order_id"]
        except HTTPException as exc:
            assert exc.detail=="CONFIRMATION_INVALID"
    with ThreadPoolExecutor(2) as pool:
        ids=list(filter(None,pool.map(confirm,range(2))))
    assert len(ids)==len(transact(db,a,"history"))==1
    with pytest.raises(HTTPException,match="NOT_FOUND"):
        transact(db,account(),"track_order",ids[0])
    assert transact(db,a,"cancel_order",ids[0])["status"]=="CANCELLED"


def test_progress(db,monkeypatch):
    a=account()
    transact(db,a,"add_to_cart",Edit(dish_id="D0001"))
    quote=transact(db,a,"preview_order")
    oid=transact(db,a,"place_order",quote["confirmation_id"])["order_id"]
    for i,state in enumerate(["PLACED","ACCEPTED","PREPARING","OUT_FOR_DELIVERY","DELIVERED"]):
        monkeypatch.setattr("backend.commerce.time.time",lambda: quote["expires_at"]-299+i*30)
        assert transact(db,a,"track_order",oid)["status"]==state
    with pytest.raises(HTTPException,match="CANCELLATION_CLOSED"):
        transact(db,a,"cancel_order",oid)
