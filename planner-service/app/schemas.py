from enum import Enum

from pydantic import BaseModel


class Day(str, Enum):
    monday = "monday"
    tuesday = "tuesday"
    wednesday = "wednesday"
    thursday = "thursday"
    friday = "friday"
    saturday = "saturday"
    sunday = "sunday"


class AssignDayRequest(BaseModel):
    recipe_ids: list[int]


class WeekPlan(BaseModel):
    week_id: str
    days: dict[str, list[int]]


class ShoppingListItem(BaseModel):
    name: str
    quantity: float
    unit: str


class ShoppingList(BaseModel):
    week_id: str
    items: list[ShoppingListItem]
