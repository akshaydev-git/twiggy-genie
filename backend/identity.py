import hashlib
import secrets
from threading import Lock
import time
from typing import Literal
from fastapi import Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import Table, Column, String, JSON, Integer, ForeignKey, select
from .db import metadata, field, engine

users = Table("users", metadata, Column("id", String, primary_key=True),
              Column("email", String, unique=True), Column("password", String),
              field("profile", JSON), field("version", Integer))
sessions = Table("sessions", metadata, Column("digest", String, primary_key=True),
                 Column("owner", ForeignKey("users.id"), nullable=False), field("expires", Integer))

CENTRES = {"Bengaluru": (12.9716,77.5946), "Mumbai": (19.076,72.8777),
           "Delhi": (28.6139,77.209), "Hyderabad": (17.385,78.4867),
           "Chennai": (13.0827,80.2707), "Pune": (18.5204,73.8567)}
ALLERGENS = {"peanut","tree_nut","dairy","soy","shellfish","egg","gluten"}
Diet = Literal["veg","jain","eggetarian","nonveg"]


def normalize(values):
    aliases = {"peanuts":"peanut","groundnuts":"peanut","groundnut":"peanut","milk":"dairy",
               "eggs":"egg","tree_nuts":"tree_nut","soya":"soy","prawns":"shellfish"}
    result = set()
    for value in values:
        key = value.strip().lower().replace(" ","_").replace("-","_")
        if key in ("nut","nuts"):
            result.update(("peanut","tree_nut"))
        else:
            result.add(aliases.get(key,key))
    if result - ALLERGENS:
        raise ValueError("Unsupported allergen")
    return sorted(result)


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Profile(Strict):
    diet: Diet
    allergens: list[str] = []
    budget: int = Field(default=500, gt=0, le=100000, strict=True)
    city: str
    address: str = Field(default="City centre", min_length=1, max_length=250)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)

    @field_validator("city")
    @classmethod
    def valid_city(cls, city):
        if city.title() not in CENTRES:
            raise ValueError("Unsupported city")
        return city.title()

    @field_validator("allergens")
    @classmethod
    def aliases(cls, values):
        return normalize(values)

    @model_validator(mode="after")
    def coordinates(self):
        if (self.lat is None) != (self.lng is None):
            raise ValueError("Provide both coordinates")
        return self


class Login(Strict):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)
    password: str = Field(min_length=8,max_length=128)

    @field_validator("email")
    @classmethod
    def canonical(cls, value):
        return value.casefold()


class Signup(Login):
    profile: Profile


# Each scrypt operation allocates about 128 MiB. Bound concurrent memory on small hosts.
password_lock=Lock()


def password_hash(password, salt):
    with password_lock:
        return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**17,
                              r=8, p=1, maxmem=256*1024*1024).hex()


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def issue(conn, uid):
    token = secrets.token_urlsafe(32)
    conn.execute(sessions.insert().values(owner=uid,digest=digest(token),expires=int(time.time())+86400))
    return {"token":token}


def register(profile, login=None):
    uid = secrets.token_hex(16)
    salt = secrets.token_hex(16)
    password = salt + ":" + password_hash(login.password,salt) if login else None
    with engine.begin() as conn:
        conn.execute(users.insert().values(id=uid,email=login.email if login else None,
                     password=password,profile=profile.model_dump(),version=1))
        return issue(conn,uid)


def authenticate(authorization):
    scheme, _, token = (authorization or "").partition(" ")
    if scheme.lower() == "bearer" and token:
        with engine.connect() as conn:
            uid = conn.scalar(select(sessions.c.owner).where(
                sessions.c.digest == digest(token),sessions.c.expires > time.time()))
            if uid:
                return uid
    raise HTTPException(401,"AUTH_REQUIRED",headers={"WWW-Authenticate":"Bearer"})


def principal(authorization: str = Header(default="")):
    return authenticate(authorization)


def profile_for(conn, uid):
    return conn.scalar(select(users.c.profile).where(users.c.id==uid))
