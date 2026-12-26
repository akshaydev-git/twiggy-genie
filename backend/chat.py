import asyncio
import json
import os
import re
from collections import Counter
from starlette.concurrency import run_in_threadpool
from weakref import WeakValueDictionary
from fastapi import APIRouter, Header
from fastapi.responses import StreamingResponse
from pydantic import Field
from sqlalchemy import Table, Column, ForeignKey, JSON, select
from . import api
from .ideas import candidates
from .hinglish import normalize as normalize_phrase
from .db import metadata
from .identity import Strict, profile_for
from .client import connect
from .planner import model_plan, interpret, summary, explain, stricter, ProviderLimit

chats=Table("chats",metadata,Column("owner",ForeignKey("users.id"),primary_key=True),
            Column("state",JSON,nullable=False))
router=APIRouter()
locks=WeakValueDictionary()


class Message(Strict):
    text:str=Field(min_length=1,max_length=1200)
    idea_id:str|None=Field(default=None,pattern=r"^D[0-9]{4}$")
    preview_id:str|None=Field(default=None,min_length=1,max_length=128)


def mode():
    return "model" if all(os.getenv(k) for k in ("MODEL_NAME","MODEL_API_KEY","MODEL_BASE_URL")) else "local"


@router.get("/api/chat")
def read_chat(uid:api.User):
    with api.engine.connect() as conn:
        data=conn.scalar(select(chats.c.state).where(chats.c.owner==uid)) or {"history":[]}
        return dict(data,mode=mode())


def save(uid,state):
    with api.engine.begin() as conn:
        conn.execute(chats.delete().where(chats.c.owner==uid))
        conn.execute(chats.insert().values(owner=uid,state=state))


async def local(text,state,profile,call):
    filters,rules,count=interpret(text)
    choices=state.get("choices",[])
    clarification=state.pop("clarification",None)
    selected=None
    if clarification:
        if clarification["kind"]=="quantity":
            if re.fullmatch(r"(?:one|two|three|four|five|ten|[1-9]\d?)",text):
                text="make it "+text
                _,rules,count=interpret(text)
                selected=clarification["dish"]
        else:
            selected=next((dish for i,dish in enumerate(clarification["ids"],1)
                           if text in (str(i),dish.lower(),{1:"first",2:"second",3:"third"}.get(i))),None)
            if selected:
                text=clarification["text"]
                _,rules,count=interpret(text)
    pick=re.fullmatch(r"(?:(?:add|order) )?(?:the )?(first|second|third|[123]|d\d{4})(?: one)?",text)
    if pick and choices:
        key=pick[1]
        dish=next((x for x in choices if x["id"]==key.upper()),None)
        if not dish and not key.startswith("d"):
            index={"first":0,"second":1,"third":2,"1":0,"2":1,"3":2}[key]
            dish=choices[index] if index<len(choices) else None
        if not dish:
            return "Which of the listed dishes should I add?"
        return await add(call,dish["id"],state.get("count",1),state.get("rules",{}))
    if re.search(r"\b(make it|remove|swap|change|instead|less spicy)\b",text):
        cart=await call("view_cart")
        items=cart.get("items",[])
        if selected and cart["cart_version"]!=clarification["version"]:
            return "The cart changed. Which dish should I edit now?"
        source=text.split(" for ")[0]
        matches=[i for i in items if i["id"].lower() in source or
                 any(w in source for w in i["name"].lower().split() if len(w)>3)]
        if selected:
            matches=[i for i in items if i["id"]==selected]
        elif len(items)==1 and (not filters.get("query") or "instead" in text or "swap" in text):
            matches=items
        if len(matches)!=1:
            if not items:
                return "Your cart is empty. Which dish should I add?"
            state["clarification"]=dict(kind="item",text=text,version=cart["cart_version"],
                                        ids=[i["id"] for i in items])
            return "Which dish should I change? "+"  ".join(
                f"{n}. {i['name']} ({i['id']})" for n,i in enumerate(items,1))
        d=matches[0]
        args=dict(dish_id=d["id"],cart_version=cart["cart_version"],request_constraints=rules)
        if "remove" in text:
            return summary(await call("add_to_cart",operation="remove",**args))
        if any(x in text for x in ("swap","instead","less spicy")):
            menu=await call("get_menu",restaurant_id=d["restaurant_id"],
                            **{k:v for k,v in rules.items() if k!="max_total"})
            target=text.split(" for ")[-1] if " for " in text else text
            term=interpret(target)[0].get("query","")
            alt=next((x for x in menu.get("items",[]) if x["id"]!=d["id"] and
                      (x["spice_level"]<d["spice_level"] if "less spicy" in text else
                       term and term in x["name"].lower())),None)
            if not alt:
                return "I couldn't find a suitable replacement at this restaurant. Try another dish?"
            args.update(operation="swap",replacement_id=alt["id"])
        else:
            amount=re.search(r"\b(?:make it|change(?: .*?)? to)\s+(one|two|three|four|five|ten|[1-9]\d?)\b",text)
            if not amount:
                state["clarification"]=dict(kind="quantity",dish=d["id"],version=cart["cart_version"])
                return f"How many portions of {d['name']} would you like?"
            count=interpret("make it "+amount[1])[2]
            args.update(operation="set",quantity=count)
        updated=await call("add_to_cart",**args)
        return summary(updated if updated.get("error") else await call("preview_order"))
    if choices and rules and not filters.get("query") and not filters.get("cuisine"):
        rules=stricter(state.get("rules",{}),rules)
        count=state.get("count",1)
        filters={**state.get("search",{}),**{k:v for k,v in rules.items() if k!="max_total"}}
        if "max_total" in rules:
            filters["max_price"]=rules["max_total"]//max(1,count)
    state.pop("choices",None)
    if not filters:
        return "What dish or cuisine would you like, and how much should I spend?"
    filters["max_price"]=min(filters.get("max_price",100000),profile["budget"]//max(count,1))
    if filters["max_price"]<1:
        return "That budget is too small. What total should I use?"
    rows=(await call("search_restaurants",**filters)).get("restaurants",[])
    if not rows:
        if count>1:
            return (f"I couldn't find {count} matching portions within the ₹{min(profile['budget'],rules.get('max_total',profile['budget']))} "
                    "budget. Would you like a smaller quantity or a different dish?")
        return "I couldn't find a matching dish within your diet, allergy and budget limits. Try another dish?"
    options=[dict(d,restaurant=p["name"]) for p in rows for d in p["items"]][:3]
    state.update(choices=options,rules=rules,count=count,search=filters)
    if re.search(r"\b(order|add|get me|buy)\b",text):
        return await add(call,options[0]["id"],count,rules)
    return "Which one would you like? "+ "  ".join(
        f"{i}. {x['name']} · ₹{x['price']} · {x['eta_minutes']} min" for i,x in enumerate(options,1))


async def add(call,key,count,rules):
    result=await call("add_to_cart",dish_id=key,quantity=count,request_constraints=rules)
    return explain(result["error"]) if result.get("error") else summary(await call("preview_order"))


async def usual(uid,profile,state,call):
    history=await run_in_threadpool(api.history,uid)
    visits=Counter(d["id"] for order in history
                   if order["city"]==profile["city"] and order["status"]!="CANCELLED"
                   for d in order["items"])
    state.pop("choices",None)
    menus={}
    rules=state.get("model_rules",state.get("rules",{}))
    for dish_id,_ in visits.most_common(6):
        rid=next(d["restaurant_id"] for o in history for d in o["items"] if d["id"]==dish_id)
        if rid not in menus:
            filters={k:v for k,v in rules.items() if k!="max_total"}
            menus[rid]=await call("get_menu",restaurant_id=rid,**filters)
        item=next((d for d in menus[rid].get("items",[]) if d["id"]==dish_id
                   and d["price"]<=rules.get("max_total",profile["budget"])),None)
        if item:
            state.update(choices=[item],count=1,rules=rules,search={"query":item["name"]})
            return f"From your past orders, {item['name']} is available for ₹{item['price']}. Add one? Choose First to preview."
    return "I couldn't find a past dish that fits your current preferences here. What would you like to try?"


async def show_idea(uid, key, state, call):
    for field in ("choices","clarification","model_rules","model_options","rules","search"):
        state.pop(field,None)
    with api.engine.connect() as conn:
        choice=next((d for d in candidates(conn,uid) if d["id"]==key),None)
    if choice:
        menu=await call("get_menu",restaurant_id=choice["restaurant_id"],limit=50)
        item=next((d for d in menu.get("items") or [] if d["id"]==key),None)
        if item:
            state.update(choices=[item],count=1,rules={},search={"query":item["name"]})
            return (f"{item['name']} from {choice['restaurant']} costs ₹{item['price']} "
                    f"and takes about {item['eta_minutes']} minutes. Add one to your cart?")
    return "That option changed. Open Meal ideas for fresh picks that fit your cart."


async def turn(uid,authorization,message,queue,observed,idea_id=None):
    async with locks.setdefault(uid,asyncio.Lock()):
        state=read_chat(uid)
        history=state["history"]
        state["model_responses"]=0
        pending=state.pop("pending",None)
        text,hinglish=normalize_phrase(message.lower().strip(" .!"))
        if observed!=(pending or {}).get("confirmation_id") and text in APPROVALS:
            await queue.put(("text","The preview changed. Review your cart before confirming."))
            await queue.put(("done",{"mode":state["mode"],"pending":None}))
            return
        trace=[]
        with api.engine.connect() as conn:
            profile=profile_for(conn,uid)
        try:
            async with asyncio.timeout(65),connect(os.getenv("INTERNAL_URL","http://127.0.0.1:8000"),authorization) as session:
                schemas=(await session.list_tools()).tools
                permitted={s.name for s in schemas}
                approved=idea_id is None and text in APPROVALS
                async def call(name,**args):
                    if name not in permitted or len(trace)>=12:
                        raise ValueError("Invalid tool request")
                    if name=="place_order" and not (approved and pending and
                            pending["confirmation_id"]==args.get("confirmation_id")):
                        return {"error":"CONFIRMATION_INVALID"}
                    await queue.put(("tool",{"name":name}))
                    response=await session.call_tool(name,args)
                    data=response.structuredContent or {"error":"INVALID_INPUT"}
                    trace.append(dict(name=name,error=data.get("error")))
                    if data.get("confirmation_id"):
                        state["pending"]=data
                    if data.get("order_id"):
                        state["order_id"]=data["order_id"]
                    if name=="add_to_cart" and not data.get("error"):
                        state.pop("choices",None)
                        state.pop("model_rules",None)
                        state.pop("model_options",None)
                    await queue.put(("result",dict(name=name,data=data)))
                    return data

                if idea_id:
                    reply=await show_idea(uid,idea_id,state,call)
                elif approved:
                    if pending:
                        reply=summary(await call("place_order",confirmation_id=pending["confirmation_id"]))
                    else:
                        reply="Please preview the cart first. No order was placed."
                elif text in ("no","never mind","stop","cancel preview"):
                    state.pop("clarification",None)
                    state.pop("choices",None)
                    state.pop("model_rules",None)
                    state.pop("model_options",None)
                    reply="I left your cart unchanged."
                elif text in ("checkout","check out","preview","review order","preview order","order now"):
                    reply=summary(await call("preview_order"))
                elif text in ("cart","view cart","show cart"):
                    reply=summary(await call("view_cart"))
                elif text in ("my usual","show my usual","order my usual"):
                    reply=await usual(uid,profile,state,call)
                elif re.fullmatch(r"(track|cancel)( my)?( order)?( [0-9a-f]{20})?",text):
                    oid=text.split()[-1] if len(text.split()[-1])==20 else state.get("order_id")
                    reply=summary(await call(text.split()[0]+"_order",order_id=oid)) if oid else "Which order ID?"
                elif state.get("clarification") or (state.get("choices") and re.fullmatch(
                        r"(?:(?:add|order) )?(?:the )?(first|second|third|[123]|d\d{4})(?: one)?",text)):
                    reply=await local(text,state,profile,call)
                elif state["mode"]=="model" and not (hinglish and text.startswith("make it ")):
                    discover=not history or bool(state.get("choices")) or not re.search(
                        r"\b(cart|change|remove|swap|instead|make it|replace|track|edit|add another)\b",text)
                    state.pop("choices",None)
                    reply=await model_plan(text if hinglish else message,history,profile,schemas,call,state,discover=discover)
                else:
                    reply=await local(text,state,profile,call)
        except ProviderLimit:
            state.pop("pending",None)
            reply="The AI request limit was reached. Check your cart, then use Explore or try again later."
            await queue.put(("error",{"message":reply}))
        except Exception:
            reply="I couldn't complete that request. Check your cart and orders before retrying."
            state.pop("pending",None)
            await queue.put(("error",{"message":reply}))
        if hinglish:
            if text=="no":
                reply="Theek hai, cart mein koi badlav nahi kiya."
            elif state.get("pending"):
                reply+=" Total check karke hi haan bolna."
            elif state.get("choices"):
                reply+=" Kaunsa chahiye? Pehla, dusra ya teesra?"
        history.extend([dict(role="user",text=message),dict(role="assistant",text=reply,trace=trace)])
        state["history"]=history[-40:]
        save(uid,state)
        for chunk in re.findall(r"\S+\s*",reply):
            await queue.put(("text",chunk))
            await asyncio.sleep(0)
        await queue.put(("done",{"mode":state["mode"],"pending":state.get("pending"),
                                 "choices":state.get("choices"),"model_responses":state["model_responses"]}))


APPROVALS={"yes","confirm","yes please","place order","confirm order","yes, place it"}


@router.post("/api/chat")
async def chat(uid:api.User,body:Message,authorization:str=Header()):
    observed=body.preview_id
    async def stream():
        queue=asyncio.Queue()
        async def run():
            try:
                await turn(uid,authorization,body.text,queue,observed,body.idea_id)
            finally:
                await queue.put(None)
        task=asyncio.create_task(run())
        try:
            while (item:=await queue.get()) is not None:
                yield "event: "+item[0]+"\ndata: "+json.dumps(item[1])+"\n\n"
        finally:
            task.cancel()
            await asyncio.gather(task,return_exceptions=True)
    return StreamingResponse(stream(),media_type="text/event-stream",headers={"Cache-Control":"no-store"})
