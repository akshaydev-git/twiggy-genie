import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, MetaData, Table, Column, Integer, String, Boolean, Float, JSON, ForeignKey

load_dotenv()
engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///twiggy.db"))
metadata = MetaData()


def field(name, kind=String):
    return Column(name, kind, nullable=False)


restaurants = Table(
    "restaurants", metadata, Column("id", String, primary_key=True),
    field("name"), field("city"), field("cuisine"),
    field("lat", Float), field("lng", Float), field("rating", Float),
    field("open_hours"), field("is_open", Boolean), field("price_band", Integer),
)

dishes = Table(
    "dishes", metadata, Column("id", String, primary_key=True),
    Column("restaurant_id", ForeignKey("restaurants.id"), nullable=False, index=True),
    field("name"), field("veg_type"), field("jain_friendly", Boolean),
    field("spice_level", Integer), field("allergens", JSON), field("price", Integer),
    field("prep_minutes", Integer), field("rating", Float),
)
