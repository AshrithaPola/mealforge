import json
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from app.redis_client import (
    DAYS_OF_WEEK,
    PLAN_UPDATED_CHANNEL,
    plan_key,
    redis_client,
    shopping_list_key,
)
from app.schemas import AssignDayRequest, Day, ShoppingList, WeekPlan
from app.worker import start_background_listener


@asynccontextmanager
async def lifespan(app: FastAPI):
    start_background_listener()
    yield


app = FastAPI(title="planner-service", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.put("/plans/{week_id}/days/{day}", response_model=WeekPlan)
def assign_day(week_id: str, day: Day, payload: AssignDayRequest):
    redis_client.hset(plan_key(week_id), day.value, json.dumps(payload.recipe_ids))

    # This is the trigger: publish the week_id, and the background
    # listener (running in this same process, see app/worker.py) picks it
    # up and rebuilds the shopping list asynchronously. The HTTP request
    # returns immediately without waiting for the aggregation to finish.
    redis_client.publish(PLAN_UPDATED_CHANNEL, week_id)

    return _get_week_plan(week_id)


@app.get("/plans/{week_id}", response_model=WeekPlan)
def get_plan(week_id: str):
    return _get_week_plan(week_id)


def _get_week_plan(week_id: str) -> WeekPlan:
    raw_days = redis_client.hgetall(plan_key(week_id))
    days = {day: json.loads(raw_days[day]) for day in DAYS_OF_WEEK if day in raw_days}
    return WeekPlan(week_id=week_id, days=days)


@app.get("/plans/{week_id}/shopping-list", response_model=ShoppingList)
def get_shopping_list(week_id: str):
    raw = redis_client.get(shopping_list_key(week_id))
    if raw is None:
        raise HTTPException(
            status_code=404,
            detail="No shopping list yet - assign recipes to a day first",
        )
    return ShoppingList(week_id=week_id, items=json.loads(raw))
