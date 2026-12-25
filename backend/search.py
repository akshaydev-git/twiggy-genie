from math import radians, sin, cos, asin, sqrt, ceil
from sqlalchemy import select
from pydantic import Field, field_validator
from .db import restaurants, dishes
from .identity import ALLERGENS, CENTRES, Diet, Strict, normalize


class Filters(Strict):
    query: str = Field(default="",max_length=100)
    cuisine: str = ""
    city: str = ""
    diet: Diet | None = None
    veg_only: bool = False
    exclude_allergens: list[str] = []
    spice_level: int | None = Field(default=None,ge=1,le=5)
    max_spice: int = Field(default=5,ge=1,le=5)
    max_price: int = Field(default=100000,ge=1)
    min_rating: float = Field(default=0,ge=0,le=5)
    max_eta_minutes: int = Field(default=10000,ge=1)
    limit: int = Field(default=10,ge=1,le=50)

    @field_validator("exclude_allergens")
    @classmethod
    def aliases(cls, values):
        return normalize(values)


def violation(profile, item, filters):
    allergens = item.get("allergens")
    kind = item.get("veg_type")
    if (not isinstance(allergens,list) or not set(allergens) <= ALLERGENS
            or set(allergens).intersection(profile["allergens"] + filters.exclude_allergens)):
        return "ALLERGEN_BLOCKED"
    allowed = {"veg":{"veg"}, "jain":{"veg"}, "eggetarian":{"veg","egg"},
               "nonveg":{"veg","egg","nonveg"}}
    for diet in [profile["diet"],filters.diet or "nonveg","veg" if filters.veg_only else "nonveg"]:
        if kind not in allowed.get(diet,()) or (diet=="jain" and item.get("jain_friendly") is not True):
            return "DIET_BLOCKED"


def travel(profile, place):
    a,b = CENTRES[profile["city"]] if profile["lat"] is None else (profile["lat"],profile["lng"])
    x,y,z,w = map(radians,(a,b,place["lat"],place["lng"]))
    h = sin((x-z)/2)**2 + cos(x)*cos(z)*sin((y-w)/2)**2
    return ceil(3*12742*asin(min(1,sqrt(h))))


def search(conn, profile, filters, rid=None, *, items_per_place=3):
    city = profile["city"]
    if filters.city and filters.city.title()!=city:
        return []
    stmt = select(restaurants).where(restaurants.c.city==city,restaurants.c.is_open,
                                     restaurants.c.rating>=filters.min_rating)
    if rid:
        stmt = stmt.where(restaurants.c.id==rid)
    places = {p.id:dict(p) for p in conn.execute(stmt).mappings()
              if filters.cuisine.lower() in p.cuisine.lower()}
    for p in places.values():
        p["items"] = []
        p["travel_minutes"] = travel(profile,p)
    for item in conn.execute(select(dishes).where(dishes.c.restaurant_id.in_(places))).mappings():
        p = places[item.restaurant_id]
        eta = item.prep_minutes+p["travel_minutes"]
        if (violation(profile,item,filters) or item.price>min(profile["budget"],filters.max_price)
            or eta>filters.max_eta_minutes or not (filters.spice_level or 1)<=item.spice_level<=filters.max_spice
            or filters.query.lower() not in " ".join([item.name,p["name"],p["cuisine"]]).lower()):
            continue
        p["items"].append(dict(item,eta_minutes=eta))
    results = []
    for p in places.values():
        if p["items"]:
            p["items"].sort(key=lambda d:(-d["rating"],d["price"],d["id"]))
            p["items"] = p["items"][:filters.limit if rid else items_per_place]
            results.append(p)
    results.sort(key=lambda p:(-p["rating"],p["id"]))
    return results[:filters.limit]
