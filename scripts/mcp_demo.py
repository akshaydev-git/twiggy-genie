"""A standalone MCP host. No backend imports or access to the app database."""
import argparse
import asyncio
import sys

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def demo(base, high_value=False, approve=input):
    origin=httpx.URL(base)
    if origin.userinfo or origin.query or origin.fragment or origin.path!="/" or not origin.host:
        raise ValueError("Pass only a server origin")
    if origin.scheme!="https" and not (origin.scheme=="http" and origin.host in ("localhost","127.0.0.1","::1")):
        raise ValueError("Remote endpoints must use HTTPS")
    profile=dict(city="Bengaluru",diet="veg",allergens=["peanuts"],budget=5000 if high_value else 500)
    # Free hosting may need a cold start. Never replay a write on timeout.
    async with httpx.AsyncClient(base_url=base,timeout=90,trust_env=False) as client:
        login=await client.post("/api/eval/token",json=profile)
        client.headers["Authorization"]="Bearer "+login.raise_for_status().json()["token"]
        async with streamable_http_client(base.rstrip("/")+"/mcp",http_client=client) as (reader,writer,_):
            async with ClientSession(reader,writer) as session:
                await session.initialize()
                tools=(await session.list_tools()).tools
                print("Discovered",", ".join(t.name for t in tools))
                expected={"search_restaurants","get_menu","add_to_cart","view_cart",
                          "preview_order","place_order","track_order","cancel_order"}
                if not expected.issubset({t.name for t in tools if t.inputSchema and t.outputSchema}):
                    raise RuntimeError("Missing tool or schema")

                async def call(name,**args):
                    result=await session.call_tool(name,args)
                    if result.isError or not result.structuredContent:
                        raise RuntimeError("Protocol error in "+name)
                    data=result.structuredContent
                    if data.get("error"):
                        raise RuntimeError(name+" rejected: "+data["error"])
                    return data

                rows=await call("search_restaurants",query="Mysore Masala Dosa",limit=50)
                place=next(r for r in rows["restaurants"] if r["id"]=="R001")
                menu=await call("get_menu",restaurant_id=place["id"])
                dish=next(d for d in menu["items"] if d["id"]=="D0001")
                await call("add_to_cart",dish_id=dish["id"],quantity=6 if high_value else 1)
                cart=await call("view_cart")
                quote=await call("preview_order")
                for stage in range(1,3 if high_value else 2):
                    if (quote.get("stage")!=stage or quote["items"]!=cart["items"]
                            or quote["total"]!=cart["total"] or quote["high_value"]!=high_value):
                        raise RuntimeError("Unexpected preview")
                    print("Simulated order at",quote["restaurant"],"to",quote["address"],quote["city"])
                    for item in quote["items"]:
                        print(item["quantity"],"x",item["name"],"INR",item["subtotal"])
                    print("Total INR",quote["total"],"ETA",quote["eta_minutes"],"min")
                    if approve(f"Approval {stage} of {2 if high_value else 1}. Type YES to continue: ").strip()!="YES":
                        print("Stopped without placing an order.")
                        return
                    quote=await call("place_order",confirmation_id=quote["confirmation_id"])
                status=await call("track_order",order_id=quote["order_id"])
                print("Tracked simulated order",status["order_id"],status["status"])
                if status["can_cancel"] and approve("Type CANCEL to cancel this order: ").strip()=="CANCEL":
                    status=await call("cancel_order",order_id=quote["order_id"])
                    print(status["status"])
                return status["status"]


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base",default="http://127.0.0.1:8765")
    parser.add_argument("--high-value",action="store_true")
    args=parser.parse_args()
    try:
        asyncio.run(demo(args.base,args.high_value))
    except (EOFError,KeyboardInterrupt):
        sys.exit("Demo interrupted.")
