"""All HTTP and MCP writes share a per-account transaction."""
import hashlib
import json
import secrets
import time
from typing import Literal
from fastapi import HTTPException
from pydantic import Field
from sqlalchemy import Table, Column, Integer, String, JSON, ForeignKey, select
from .db import field, metadata, dishes, restaurants
from .identity import users, Strict
from .search import Filters, travel, violation

carts = Table("carts",metadata,Column("owner",ForeignKey("users.id"),primary_key=True),
              field("items",JSON),field("rules",JSON),field("version",Integer),Column("quote",JSON))
orders = Table("orders",metadata,Column("id",String,primary_key=True),
               Column("owner",ForeignKey("users.id"),nullable=False,index=True),
               Column("receipt",String,unique=True),field("snapshot",JSON),
               field("created",Integer),field("stage",Integer))
groups = Table("group_links",metadata,Column("owner",ForeignKey("users.id"),primary_key=True),
               Column("digest",String,unique=True,nullable=False),field("expires",Integer))
STATES = ["PLACED","ACCEPTED","PREPARING","OUT_FOR_DELIVERY","DELIVERED"]


class Rules(Filters):
    max_total: int = Field(default=100000,gt=0)


class Edit(Strict):
    dish_id: str
    quantity: int = Field(default=1,ge=0,le=99,strict=True)
    operation: Literal["add","set","remove","swap"]="add"
    replacement_id: str | None = None
    cart_version: int | None = None
    request_constraints: Rules | None = None


class Approval(Strict):
    confirmation_id: str = Field(min_length=1,max_length=128)


def require(condition, code, status=409):
    if not condition:
        raise HTTPException(status,code)


def check_item(profile, item, rule, minutes):
    error = violation(profile,item,rule)
    require(not error,error)
    require(minutes<=rule.max_eta_minutes,"ETA_EXCEEDED")
    require((rule.spice_level or 1)<=item.spice_level<=rule.max_spice,"SPICE_MISMATCH")
    require(item.price<=rule.max_price,"PRICE_EXCEEDED")


def snapshot(conn, profile, cart):
    lines, total, eta, restaurant = [], 0, 0, None
    rules = [Rules.model_validate(x) for x in cart["rules"]] or [Rules()]
    budget = min(profile["budget"],*(r.max_total for r in rules))
    for item_id, qty in sorted(cart["items"].items()):
        item = conn.execute(select(dishes).where(dishes.c.id==item_id)).mappings().first()
        require(item,"INVALID_DISH",404)
        if restaurant is None:
            restaurant = conn.execute(select(restaurants).where(
                restaurants.c.id==item.restaurant_id)).mappings().one()
            require(restaurant.is_open,"RESTAURANT_CLOSED")
            require(restaurant.city==profile["city"],"CITY_MISMATCH")
        require(restaurant.id==item.restaurant_id,"CART_CONFLICT")
        minutes = travel(profile,restaurant)+item.prep_minutes
        for rule in rules:
            check_item(profile,item,rule,minutes)
        eta = max(minutes,eta)
        total += qty*item.price
        lines.append(dict(item,quantity=qty,subtotal=qty*item.price))
    require(total<=budget,"BUDGET_EXCEEDED")
    return dict(items=lines,restaurant=restaurant.name if restaurant else None,
                total=total,cart_version=cart["version"],eta_minutes=eta,budget=budget,
                city=profile["city"],address=profile["address"],constraints=cart["rules"])


def change(cart, edit):
    items = cart["items"].copy()
    key = edit.dish_id
    require(edit.cart_version in (None,cart["version"]),"CART_CHANGED")
    if edit.operation in ("remove","swap"):
        require(key in items,"NOT_IN_CART")
        previous = items.pop(key)
        if edit.operation=="swap":
            key = edit.replacement_id
            require(key,"MISSING_REPLACEMENT",422)
            items[key] = items.get(key,0)+previous
    elif edit.operation=="set" and edit.quantity==0:
        require(key in items,"NOT_IN_CART")
        del items[key]
    else:
        require(edit.quantity>0,"INVALID_QUANTITY")
        items[key] = edit.quantity+(items.get(key,0) if edit.operation=="add" else 0)
    require(all(0<n<=99 for n in items.values()),"INVALID_QUANTITY")
    if edit.request_constraints:
        rule = edit.request_constraints.model_dump(exclude_defaults=True)
        if rule and rule not in cart["rules"]:
            cart["rules"].append(rule)
    cart.update(items=items,version=cart["version"]+1,quote=None)
    if not items:
        cart["rules"]=[]


def order_state(conn, row, now, cancel=False):
    stage = row.stage
    if stage>=0:
        stage = max(stage,min(4,(now-row.created)//30))
        if cancel:
            require(stage<2,"CANCELLATION_CLOSED")
            stage = -1
    if stage!=row.stage:
        conn.execute(orders.update().where(orders.c.id==row.id).values(stage=stage))
    return dict(row.snapshot,order_id=row.id,placed_at=row.created,
                status=STATES[stage] if stage>=0 else "CANCELLED",
                can_cancel=stage in (0,1),seconds_remaining=max(0,row.created+120-now) if 0<=stage<4 else 0)


def transact(db, uid, action, payload=None):
    with db.begin() as conn:
        # Serialize edits and redemptions, including the very first cart write.
        conn.execute(users.update().where(users.c.id==uid).values(version=users.c.version))
        user = conn.execute(select(users).where(users.c.id==uid)).one()
        now = int(time.time())
        if action in ("history","track_order","cancel_order"):
            query = select(orders).where(orders.c.owner==uid)
            if action=="history":
                return [order_state(conn,o,now) for o in conn.execute(query.order_by(orders.c.created.desc()))]
            row = conn.execute(query.where(orders.c.id==payload)).first()
            require(row,"NOT_FOUND",404)
            return order_state(conn,row,now,action=="cancel_order")

        record = conn.execute(select(carts).where(carts.c.owner==uid)).mappings().first()
        cart = dict(record) if record else dict(owner=uid,items={},rules=[],version=0,quote=None)
        if action=="add_to_cart":
            change(cart,payload)
        if action=="place_order":
            quote = cart["quote"]
            require(quote and quote["id"]==payload,"CONFIRMATION_INVALID")
            require(quote["expires"]>now,"PREVIEW_EXPIRED")
        try:
            result = snapshot(conn,user.profile,cart)
        except HTTPException as exc:
            # Preserve the ability to clear an invalid cart after a profile change.
            if action!="view_cart" and not (action=="add_to_cart" and
                    (payload.operation=="remove" or (payload.operation=="set" and payload.quantity==0))):
                raise
            result = dict(items=[{"id":k,"name":k,"quantity":v} for k,v in cart["items"].items()],
                          total=None,cart_version=cart["version"],error=exc.detail)
        if action=="view_cart":
            return result
        # Freeze shared additions when the owner edits or previews via any client.
        conn.execute(groups.delete().where(groups.c.owner==uid))
        if action in ("preview_order","place_order"):
            require(cart["items"],"CART_EMPTY")
            signature = hashlib.sha256(json.dumps([uid,user.version,result],sort_keys=True).encode()).hexdigest()
            if action=="place_order":
                require(quote["signature"]==signature,"CART_CHANGED")
            if action=="preview_order" or (result["total"]>2000 and quote["stage"]==1):
                stage = 1 if action=="preview_order" else 2
                token = secrets.token_urlsafe(24)
                cart["quote"]=dict(id=token,expires=now+300,signature=signature,stage=stage)
                result.update(confirmation_id=token,expires_at=now+300,stage=stage,
                              status="AWAITING_CONFIRMATION" if stage==1 else "SECOND_CONFIRMATION_REQUIRED",
                              high_value=result["total"]>2000)
            else:
                oid = secrets.token_hex(10)
                conn.execute(orders.insert().values(id=oid,owner=uid,created=now,stage=0,
                             receipt=hashlib.sha256(payload.encode()).hexdigest(),snapshot=result))
                cart.update(items={},rules=[],quote=None,version=cart["version"]+1)
                result = dict(result,order_id=oid,status="PLACED")
        if record:
            conn.execute(carts.update().where(carts.c.owner==uid).values(**cart))
        else:
            conn.execute(carts.insert().values(**cart))
        return result
