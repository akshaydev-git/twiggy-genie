"""Stateless Streamable HTTP endpoint. The caller never supplies an account ID."""
import os
from contextvars import ContextVar
from typing import Annotated, Literal
from pydantic import Field
from fastapi import HTTPException
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import JSONResponse
from . import api, responses
from .identity import authenticate, profile_for, Diet
from .search import search, Filters
from .commerce import Edit, Rules, transact

subject = ContextVar("subject")
Heat = Annotated[int, Field(ge=1,le=5)]
Positive = Annotated[int, Field(ge=1)]
Limit = Annotated[int, Field(ge=1,le=50)]
Identifier = Annotated[str, Field(min_length=1,max_length=128)]
hosts = ["127.0.0.1:*","localhost:*","[::1]:*","127.0.0.1","localhost"]
if os.getenv("PUBLIC_HOST"):
    hosts.append(os.environ["PUBLIC_HOST"])
server = FastMCP("Twiggy",stateless_http=True,json_response=True,
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=True,
        allowed_hosts=hosts,allowed_origins=["http://localhost:*","http://127.0.0.1:*"]+
        ["https://"+h for h in hosts]))


def dispatch(name, args):
    uid=subject.get()
    try:
        if name in ("get_menu","search_restaurants"):
            rid=args.pop("restaurant_id",None)
            if rid is not None and not rid.strip():
                return {"error":"INVALID_RESTAURANT"}
            with api.engine.connect() as conn:
                rows=search(conn,profile_for(conn,uid),Filters(**args),rid)
            if rid:
                return {"items":rows[0]["items"] if rows else []}
            return {"restaurants":rows}
        value=Edit(**args) if name=="add_to_cart" else args.get("confirmation_id",args.get("order_id"))
        return transact(api.engine,uid,name,value)
    except HTTPException as exc:
        return {"error":exc.detail}
    except ValueError:
        return {"error":"INVALID_INPUT"}


@server.tool()
async def search_restaurants(query:str="", cuisine:str="", city:str="", diet:Diet|None=None,
        veg_only:bool=False, exclude_allergens:list[str]=[], spice_level:Heat|None=None,
        max_spice:Heat=5,max_price:Positive=100000,min_rating:Annotated[float,Field(ge=0,le=5)]=0,
        max_eta_minutes:Positive=10000,limit:Limit=10) -> responses.SearchResult:
    """Find open restaurants and safe dishes. spice_level is minimum heat, from 1 to 5."""
    return await run_in_threadpool(dispatch,"search_restaurants",locals())


@server.tool()
async def get_menu(restaurant_id:Identifier,query:str="",diet:Diet|None=None,veg_only:bool=False,
        exclude_allergens:list[str]=[],spice_level:Heat|None=None,max_spice:Heat=5,
        max_price:Positive=100000,max_eta_minutes:Positive=10000,limit:Limit=25) -> responses.MenuResult:
    """List matching safe dishes at a restaurant using its original R ID."""
    return await run_in_threadpool(dispatch,"get_menu",locals())


@server.tool()
async def add_to_cart(dish_id:Identifier,quantity:Annotated[int,Field(ge=0,le=99,strict=True)]=1,
        operation:Literal["add","set","remove","swap"]="add",
        replacement_id:Identifier|None=None,cart_version:Annotated[int,Field(ge=0)]|None=None,
        request_constraints:Rules|None=None) -> responses.CartResult:
    """Edit one cart. For swap provide original dish_id and replacement_id. Preserve stricter constraints."""
    return await run_in_threadpool(dispatch,"add_to_cart",locals())


@server.tool()
async def view_cart() -> responses.CartResult:
    """Read the current cart and total in rupees."""
    return await run_in_threadpool(dispatch,"view_cart",{})


@server.tool()
async def preview_order() -> responses.PreviewResult:
    """Create an expiring summary. Show it and wait for user confirmation."""
    return await run_in_threadpool(dispatch,"preview_order",{})


@server.tool()
async def place_order(confirmation_id:Identifier) -> responses.PlacementResult:
    """Redeem an explicitly approved preview. A second stage needs separate approval."""
    return await run_in_threadpool(dispatch,"place_order",locals())


@server.tool()
async def track_order(order_id:Identifier) -> responses.OrderResult:
    """Check simulated delivery progress."""
    return await run_in_threadpool(dispatch,"track_order",locals())


@server.tool()
async def cancel_order(order_id:Identifier) -> responses.OrderResult:
    """Cancel an explicitly requested order before preparation starts."""
    return await run_in_threadpool(dispatch,"cancel_order",locals())


transport=server.streamable_http_app()


class AuthenticatedMCP:
    async def __call__(self,scope,receive,send):
        try:
            uid=await run_in_threadpool(authenticate,Request(scope).headers.get("authorization"))
        except HTTPException as exc:
            return await JSONResponse({"error":exc.detail},401,headers=exc.headers)(scope,receive,send)
        token=subject.set(uid)
        try:
            await transport(scope,receive,send)
        finally:
            subject.reset(token)
