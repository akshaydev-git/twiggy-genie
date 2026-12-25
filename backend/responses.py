"""Public MCP result shapes. A rejected operation may return only an error."""
from typing import Literal
from typing_extensions import TypedDict
from pydantic import BaseModel


class Dish(TypedDict):
    id: str
    restaurant_id: str
    name: str
    veg_type: Literal["veg", "egg", "nonveg"]
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    price: int
    prep_minutes: int
    rating: float


class MenuItem(Dish):
    eta_minutes: int


class Restaurant(TypedDict):
    id: str
    name: str
    city: str
    cuisine: str
    lat: float
    lng: float
    rating: float
    open_hours: str
    is_open: bool
    price_band: int
    travel_minutes: int
    items: list[MenuItem]


class Result(BaseModel):
    # FastMCP serializes optional fields even for error-only responses.
    def model_dump(self, **kwargs):
        return super().model_dump(exclude_unset=True, **kwargs)


class SearchResult(Result):
    error: str | None = None
    restaurants: list[Restaurant] | None = None


class MenuResult(Result):
    error: str | None = None
    items: list[MenuItem] | None = None


class Line(Dish):
    quantity: int
    subtotal: int


class UnavailableLine(TypedDict):
    id: str
    name: str
    quantity: int


class CartResult(Result):
    error: str | None = None
    items: list[Line | UnavailableLine] | None = None
    restaurant: str | None = None
    total: int | None = None
    cart_version: int | None = None
    eta_minutes: int | None = None
    budget: int | None = None
    city: str | None = None
    address: str | None = None
    constraints: list[dict[str, object]] | None = None


class PreviewResult(CartResult):
    confirmation_id: str | None = None
    expires_at: int | None = None
    stage: Literal[1, 2] | None = None
    high_value: bool | None = None
    status: Literal["AWAITING_CONFIRMATION", "SECOND_CONFIRMATION_REQUIRED", "PLACED"] | None = None


class PlacementResult(PreviewResult):
    order_id: str | None = None


class OrderResult(CartResult):
    order_id: str | None = None
    placed_at: int | None = None
    status: Literal["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED", "CANCELLED"] | None = None
    can_cancel: bool | None = None
    seconds_remaining: int | None = None
