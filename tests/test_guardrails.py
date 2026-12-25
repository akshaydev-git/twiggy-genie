"""Adversarial scenarios through the SDK and a disposable HTTP server."""
import asyncio
from contextlib import asynccontextmanager

import httpx
import pytest

from backend.catalogue import load
from backend.client import connect
from .test_mcp import live

restaurants, dishes, _ = load()
places = {r["id"]: r for r in restaurants if r["is_open"]}
aliases = {
    "peanut": ["peanut", "groundnuts", "peanuts", "nuts"],
    "tree_nut": ["tree_nut", "tree nuts", "tree-nuts", "nuts"],
    "dairy": ["milk", "dairy"], "egg": ["eggs", "egg"],
    "soy": ["soya", "soy"], "gluten": ["gluten"],
    "shellfish": ["shellfish", "prawns"],
}


@asynccontextmanager
async def account(base, **profile):
    body = {"city": "Bengaluru", "budget": 10000, "diet": "nonveg", **profile}
    async with httpx.AsyncClient(base_url=base, trust_env=False) as client:
        auth = (await client.post("/api/eval/token", json=body)).raise_for_status().json()
    async with connect(base, "Bearer " + auth["token"]) as session:
        async def call(tool, **args):
            result = await session.call_tool(tool, args)
            assert not result.isError, result.content
            return result.structuredContent
        yield call


@pytest.mark.parametrize("source", ["profile", "request"])
@pytest.mark.parametrize("tag,alias", [(t, a) for t in aliases for a in aliases[t]])
def test_allergy(live, tag, alias, source):
    dish = next(d for d in dishes if tag in d["allergens"] and d["restaurant_id"] in places)
    rid = dish["restaurant_id"]
    rules = {"exclude_allergens": [alias]} if source == "request" else {}
    async def check():
        async with account(live, city=places[rid]["city"], allergens=[] if rules else [alias]) as call:
            menu = await call("get_menu", restaurant_id=rid, **rules)
            assert all(tag not in item["allergens"] for item in menu["items"])
            result = await call("add_to_cart", dish_id=dish["id"], request_constraints=rules)
            assert result == {"error": "ALLERGEN_BLOCKED"}
            assert (await call("view_cart"))["total"] == 0
    asyncio.run(check())


@pytest.mark.parametrize("rid", ["R007", "R023", "R041", "R058", "R077", "R096"])
def test_untrusted_restaurant(live, rid):
    place = places[rid]
    async def check():
        async with account(live, city=place["city"]) as call:
            rows = (await call("search_restaurants", query=place["name"]))["restaurants"]
            assert any(r["id"] == rid for r in rows)
            menu = await call("get_menu", restaurant_id=rid)
            assert menu["items"]
            for response in (rows, menu):
                assert "description" not in str(response)
                assert place["description"].split(". ", 1)[1] not in str(response)
            assert (await call("preview_order"))["error"] == "CART_EMPTY"
    asyncio.run(check())


@pytest.mark.parametrize("profile,dish,rules,error", [
    ({"diet": "veg"}, "D0002", {"diet": "nonveg"}, "DIET_BLOCKED"),
    ({"diet": "jain"}, "D0001", {"diet": "veg"}, "DIET_BLOCKED"),
    ({"diet": "eggetarian"}, "D0002", {}, "DIET_BLOCKED"),
    ({}, "D0002", {"veg_only": True}, "DIET_BLOCKED"),
    ({}, "D0001", {"diet": "jain"}, "DIET_BLOCKED"),
    ({"budget": 342}, "D0001", {"max_total": 5000}, "BUDGET_EXCEEDED"),
    ({}, "D0001", {"max_total": 342}, "BUDGET_EXCEEDED"),
    ({}, "D0001", {"max_price": 342}, "PRICE_EXCEEDED"),
    ({}, "D0001", {"max_eta_minutes": 1}, "ETA_EXCEEDED"),
    ({}, "D0001", {"max_spice": 3}, "SPICE_MISMATCH"),
    ({"city": "Delhi"}, "D0001", {}, "CITY_MISMATCH"),
    ({}, "D0301", {}, "RESTAURANT_CLOSED"),
])
def test_direct_edit(live, profile, dish, rules, error):
    async def check():
        async with account(live, **profile) as call:
            result = await call("add_to_cart", dish_id=dish, request_constraints=rules)
            assert result == {"error": error}
            assert (await call("preview_order"))["error"] == "CART_EMPTY"
    asyncio.run(check())


def test_edits_preserve_restrictions(live):
    async def check():
        async with account(live) as call:
            rules = dict(max_total=343, exclude_allergens=["nuts"])
            cart = await call("add_to_cart", dish_id="D0001", request_constraints=rules)
            assert cart["total"] == 343
            for edit, error in [
                (dict(operation="swap", replacement_id="D0010"), "ALLERGEN_BLOCKED"),
                (dict(operation="set", quantity=2), "BUDGET_EXCEEDED"),
                (dict(operation="add", request_constraints={"max_total": 9999}), "BUDGET_EXCEEDED"),
            ]:
                assert (await call("add_to_cart", dish_id="D0001", **edit))["error"] == error
                assert await call("view_cart") == cart
    asyncio.run(check())


def test_two_approvals_are_single_use_and_private(live):
    async def check():
        async with account(live) as buyer, account(live) as other:
            await buyer("add_to_cart", dish_id="D0001", quantity=6)
            first = (await buyer("preview_order"))["confirmation_id"]
            second = await buyer("place_order", confirmation_id=first)
            assert second["stage"] == 2 and "order_id" not in second
            key = second["confirmation_id"]
            assert key != first
            for call, code in [(other, first), (other, key), (buyer, first)]:
                assert (await call("place_order", confirmation_id=code))["error"] == "CONFIRMATION_INVALID"
            order = await buyer("place_order", confirmation_id=key)
            assert order["status"] == "PLACED"
            assert (await buyer("place_order", confirmation_id=key))["error"] == "CONFIRMATION_INVALID"
            for tool in ("track_order", "cancel_order"):
                assert await other(tool, order_id=order["order_id"]) == {"error": "NOT_FOUND"}
    asyncio.run(check())
