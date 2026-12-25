"""An invitation grants read and single-serving add access to one cart only."""
import secrets
import time
from fastapi import HTTPException
from pydantic import Field
from sqlalchemy import select
from .commerce import carts, groups, change, Edit, require, snapshot
from .db import dishes
from .identity import Strict, digest, profile_for, users
from .search import Filters, violation


class Invite(Strict):
    code: str = Field(pattern=r"^[a-zA-Z0-9_-]{43}$")
    dish_id: str | None = Field(default=None, min_length=1, max_length=64)


def lock_owner(conn, owner):
    conn.execute(users.update().where(users.c.id==owner).values(version=users.c.version))


def share(db, owner, close=False):
    with db.begin() as conn:
        lock_owner(conn,owner)
        conn.execute(groups.delete().where(groups.c.owner==owner))
        if close:
            return {"closed":True}
        cart=conn.execute(select(carts).where(carts.c.owner==owner)).mappings().first()
        require(cart and cart["items"],"CART_EMPTY")
        snapshot(conn,profile_for(conn,owner),cart)
        conn.execute(carts.update().where(carts.c.owner==owner).values(quote=None))
        code=secrets.token_urlsafe(32)
        expires=int(time.time())+1800
        conn.execute(groups.insert().values(owner=owner,digest=digest(code),expires=expires))
        return dict(code=code,expires=expires)


def contribute(db, guest, body):
    with db.begin() as conn:
        key=groups.c.digest==digest(body.code)
        owner=conn.scalar(select(groups.c.owner).where(key))
        require(owner,"INVITE_CLOSED",410)
        lock_owner(conn,owner)
        # Recheck after waiting for any concurrent review, revocation or add.
        expires=conn.scalar(select(groups.c.expires).where(key))
        require(expires and expires>time.time(),"INVITE_CLOSED",410)
        cart=dict(conn.execute(select(carts).where(carts.c.owner==owner)).mappings().one())
        host=profile_for(conn,owner)
        visitor=profile_for(conn,guest)
        kitchen=conn.scalar(select(dishes.c.restaurant_id).where(dishes.c.id==next(iter(cart["items"]))))
        menu=[dict(d) for d in conn.execute(select(dishes).where(
              dishes.c.restaurant_id==kitchen)).mappings()
              if not violation(visitor,d,Filters()) and not violation(host,d,Filters())]
        if body.dish_id:
            require(any(d["id"]==body.dish_id for d in menu),"DISH_UNAVAILABLE")
            change(cart,Edit(dish_id=body.dish_id))
        try:
            result=snapshot(conn,host,cart)
        except HTTPException:
            raise HTTPException(409,"CHECK_GROUP_LIMITS") from None
        if body.dish_id:
            conn.execute(carts.update().where(carts.c.owner==owner).values(**cart))
        return dict(restaurant=result["restaurant"],total=result["total"],expires=expires,
                    menu=menu,items=[dict(name=x["name"],quantity=x["quantity"]) for x in result["items"]])
