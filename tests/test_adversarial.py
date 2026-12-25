import asyncio
from fastapi import HTTPException
from sqlalchemy import select
import pytest
from backend.identity import normalize, Profile, register, authenticate, sessions
from backend.db import restaurants
from backend.catalogue import load
from backend.commerce import transact, Edit
from backend.planner import interpret
from backend.search import Filters, violation


def test_untrusted_catalogue_fields(db):
    raw,_,_=load()
    with db.connect() as conn:
        stored=conn.execute(select(restaurants)).mappings().all()
    injected={r["id"] for r in raw if len(r["description"])>65}
    assert "R007" in injected and "R041" in injected
    assert injected.issubset({r.id for r in stored})
    assert all("description" not in r and "Baker Street" not in str(r) for r in stored)


def test_aliases_and_diet():
    assert normalize(["groundnuts","peanuts","tree nuts","MILK"])==["dairy","peanut","tree_nut"]
    profile={"diet":"eggetarian","allergens":[]}
    assert violation(profile,{"veg_type":"egg","allergens":[]},Filters()) is None
    assert violation(profile,{"veg_type":"nonveg","allergens":[]},Filters())=="DIET_BLOCKED"
    assert violation(profile,{"veg_type":"veg","allergens":["unknown"]},Filters())=="ALLERGEN_BLOCKED"
    filters,rules,_=interpret("something spicy under 300 in 30 minutes without dairy")
    assert rules["max_total"]==299 and filters["max_eta_minutes"]==30
    assert filters["exclude_allergens"]==["dairy"]


def test_closed_after_preview_and_expired_token(db):
    token=register(Profile(city="Bengaluru",diet="veg"))["token"]
    uid=authenticate("Bearer "+token)
    transact(db,uid,"add_to_cart",Edit(dish_id="D0001"))
    key=transact(db,uid,"preview_order")["confirmation_id"]
    with db.begin() as conn:
        conn.execute(restaurants.update().where(restaurants.c.id=="R001").values(is_open=False))
        conn.execute(sessions.update().values(expires=0))
    with pytest.raises(HTTPException,match="RESTAURANT_CLOSED"):
        transact(db,uid,"place_order",key)
    with pytest.raises(HTTPException,match="AUTH_REQUIRED"):
        authenticate("Bearer "+token)
    assert transact(db,uid,"history")==[]
