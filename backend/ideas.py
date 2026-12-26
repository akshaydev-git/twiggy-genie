"""Offer only dishes that can be added to the current basket."""
import re
from fastapi import HTTPException
from sqlalchemy import select
from .commerce import carts, snapshot, Rules, check_item
from .identity import profile_for
from .search import search, Filters


def candidates(conn, uid):
    profile = profile_for(conn, uid)
    cart = conn.execute(select(carts).where(carts.c.owner == uid)).mappings().first()
    budget, restaurant, rules = profile["budget"], None, []
    if cart and cart["items"]:
        try:
            current = snapshot(conn, profile, cart)
        except HTTPException:
            return []
        budget = current["budget"] - current["total"]
        restaurant = current["items"][0]["restaurant_id"]
        rules = [Rules.model_validate(rule) for rule in cart["rules"]]
    if budget < 1:
        return []
    rows = search(conn, profile, Filters(limit=50, max_price=budget), restaurant, items_per_place=50)
    items = []
    for place in rows:
        for dish in place["items"]:
            if cart and cart["items"].get(dish["id"], 0) >= 99:
                continue
            try:
                for rule in rules:
                    check_item(profile, dish, rule, dish["eta_minutes"])
            except HTTPException:
                continue
            items.append(dict(dish, restaurant=place["name"]))
    return items


def ideas(conn, uid, hour):
    items = candidates(conn, uid)
    if 5 <= hour < 11:
        meal = ("☀️", "Breakfast", "idli|dosa|upma|paratha|vada")
    elif 11 <= hour < 15:
        meal = ("🍛", "Lunch break", "thali|rice|biryani|khichdi")
    elif 15 <= hour < 18:
        meal = ("🫖", "Tea break", "chaat|puri|pav|dabeli|chikki")
    elif 18 <= hour < 22:
        meal = ("🍲", "Dinner time", "paneer|biryani|thali|dal|curry")
    else:
        meal = ("🌙", "Late bite", "salad|soup|roll|dosa|idli")
    picks = []

    def pick(icon, title, key):
        if not items:
            return
        dish = min(items, key=lambda d: (key(d), -d["rating"], d["price"], d["id"]))
        name = dish["name"].split(" (")[0]
        items[:] = [d for d in items if d["name"].split(" (")[0] != name]
        picks.append(dict(icon=icon, title=title, name=name, id=dish["id"],
                          price=dish["price"], eta=dish["eta_minutes"]))

    pick(meal[0], meal[1], lambda d: not re.search(meal[2], d["name"], re.I))
    pick("⏱️", "Quick pick", lambda d: d["eta_minutes"])
    pick("💸", "Value pick", lambda d: d["price"])
    pick("⭐", "Highly rated", lambda d: -d["rating"])
    return picks
