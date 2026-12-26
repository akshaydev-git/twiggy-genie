import asyncio
import json
import secrets
from fastapi.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Header, Query
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from .db import engine
from .limits import limit_auth
from .identity import (Login, Signup, Profile, register, issue, digest, password_hash,
                       users, sessions, principal, profile_for)
from .search import search, Filters
from .commerce import transact, Edit, Approval
from .groups import Invite, share, contribute
from .commerce import groups
from .ideas import ideas

router = APIRouter(prefix="/api")
User = Annotated[str,Depends(principal)]


@router.post("/eval/token",dependencies=[Depends(limit_auth)])
def evaluation(body: Profile):
    return register(body)


@router.post("/auth/signup",dependencies=[Depends(limit_auth)])
def signup(body: Signup):
    try:
        return register(body.profile,body)
    except IntegrityError:
        raise HTTPException(409,"EMAIL_IN_USE")


@router.post("/auth/login",dependencies=[Depends(limit_auth)])
def login(body: Login):
    with engine.begin() as conn:
        row = conn.execute(select(users).where(users.c.email==body.email)).first()
        salt, expected = row.password.split(":") if row else ("00"*16,"")
        if not secrets.compare_digest(expected,password_hash(body.password,salt)):
            raise HTTPException(401,"INVALID_CREDENTIALS")
        return issue(conn,row.id)


@router.post("/auth/logout")
def logout(uid: User, authorization: str = Header()):
    with engine.begin() as conn:
        conn.execute(sessions.delete().where(sessions.c.owner==uid,
                     sessions.c.digest==digest(authorization.split(" ",1)[1])))
    return {"ok":True}


@router.get("/profile")
def profile(uid: User):
    with engine.connect() as conn:
        return profile_for(conn,uid)


@router.patch("/profile")
def edit(uid: User, changes: dict):
    with engine.begin() as conn:
        conn.execute(users.update().where(users.c.id==uid).values(version=users.c.version+1))
        current = profile_for(conn,uid)
        if "city" in changes and changes["city"]!=current["city"]:
            current.update(lat=None,lng=None,address="City centre")
        try:
            data = Profile.model_validate({**current,**changes}).model_dump()
        except ValidationError:
            raise HTTPException(422,"INVALID_PROFILE")
        conn.execute(users.update().where(users.c.id==uid).values(profile=data))
        conn.execute(groups.delete().where(groups.c.owner==uid))
        return data


@router.get("/restaurants")
def catalogue(uid: User, filters: Annotated[Filters,Query()]):
    with engine.connect() as conn:
        return search(conn,profile_for(conn,uid),filters)


@router.get("/restaurants/{rid}/menu")
def menu(uid: User, rid: str, filters: Annotated[Filters,Query()]):
    with engine.connect() as conn:
        matches = search(conn,profile_for(conn,uid),filters,rid)
        return matches[0]["items"] if matches else []


@router.get("/explore")
def explore(uid: User, filters: Annotated[Filters,Query()]):
    """Return the matching variants together, without a request per restaurant."""
    with engine.connect() as conn:
        return search(conn,profile_for(conn,uid),filters,items_per_place=25)


@router.get("/ideas")
def meal_ideas(uid: User, hour: int = Query(ge=0,le=23)):
    with engine.connect() as conn:
        return ideas(conn,uid,hour)


@router.post("/group")
def start_group(uid: User):
    return share(engine,uid)


@router.delete("/group")
def stop_group(uid: User):
    return share(engine,uid,close=True)


@router.post("/group/visit")
def visit_group(uid: User, body: Invite):
    return contribute(engine,uid,body)


@router.get("/cart")
def cart(uid: User):
    return transact(engine,uid,"view_cart")


@router.post("/cart/items")
def edit_cart(uid: User, body: Edit):
    return transact(engine,uid,"add_to_cart",body)


@router.post("/cart/preview")
def preview(uid: User):
    return transact(engine,uid,"preview_order")


@router.post("/orders")
def place(uid: User, body: Approval):
    return transact(engine,uid,"place_order",body.confirmation_id)


@router.get("/orders")
def history(uid: User):
    return transact(engine,uid,"history")


@router.get("/orders/{oid}")
def track(uid: User, oid: str):
    return transact(engine,uid,"track_order",oid)


@router.post("/orders/{oid}/cancel")
def cancel(uid: User, oid: str):
    return transact(engine,uid,"cancel_order",oid)


@router.get("/orders/{oid}/events")
async def events(uid: User, oid: str, authorization: str = Header()):
    current=await run_in_threadpool(track,uid,oid)

    async def updates(order):
        previous=None
        while True:
            if order["status"]!=previous:
                previous=order["status"]
                fields=("order_id","status","can_cancel","seconds_remaining")
                yield "event: status\ndata: "+json.dumps({k:order[k] for k in fields})+"\n\n"
            else:
                yield ": keepalive\n\n"
            if not order["seconds_remaining"]:
                return
            await asyncio.sleep(5)
            try:
                if await run_in_threadpool(principal,authorization)!=uid:
                    return
                order=await run_in_threadpool(track,uid,oid)
            except HTTPException:
                return

    return StreamingResponse(updates(current),media_type="text/event-stream",
                             headers={"Cache-Control":"no-store","X-Accel-Buffering":"no"})
