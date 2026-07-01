import json
import logging
import threading

import httpx

from app.config import RECIPE_SERVICE_URL
from app.redis_client import (
    PLAN_UPDATED_CHANNEL,
    plan_key,
    redis_client,
    shopping_list_key,
)

logger = logging.getLogger("planner-service.worker")


def _fetch_recipe(recipe_id: int) -> dict | None:
    try:
        resp = httpx.get(f"{RECIPE_SERVICE_URL}/recipes/{recipe_id}", timeout=5.0)
        resp.raise_for_status()
        return resp.json()
    except httpx.HTTPError:
        logger.warning("could not fetch recipe %s from recipe-service", recipe_id)
        return None


def rebuild_shopping_list(week_id: str) -> None:
    """Aggregate ingredients across every recipe planned for a week.

    Same ingredient name + unit across multiple recipes gets summed into
    one line, e.g. two recipes each needing "2 cup flour" become one
    "4 cup flour" entry.
    """
    day_fields = redis_client.hgetall(plan_key(week_id))

    recipe_ids: set[int] = set()
    for raw_ids in day_fields.values():
        recipe_ids.update(json.loads(raw_ids))

    totals: dict[tuple[str, str], float] = {}
    for recipe_id in recipe_ids:
        recipe = _fetch_recipe(recipe_id)
        if recipe is None:
            continue
        for ingredient in recipe["ingredients"]:
            key = (ingredient["name"], ingredient["unit"])
            totals[key] = totals.get(key, 0) + ingredient["quantity"]

    items = [
        {"name": name, "unit": unit, "quantity": quantity}
        for (name, unit), quantity in sorted(totals.items())
    ]
    redis_client.set(shopping_list_key(week_id), json.dumps(items))
    logger.info("rebuilt shopping list for week %s (%d items)", week_id, len(items))


def _listen() -> None:
    pubsub = redis_client.pubsub()
    pubsub.subscribe(PLAN_UPDATED_CHANNEL)
    logger.info("subscribed to '%s', waiting for plan updates", PLAN_UPDATED_CHANNEL)
    for message in pubsub.listen():
        if message["type"] != "message":
            continue
        week_id = message["data"]
        try:
            rebuild_shopping_list(week_id)
        except Exception:
            logger.exception("failed to rebuild shopping list for week %s", week_id)


def start_background_listener() -> None:
    # A daemon thread so it doesn't block uvicorn's shutdown. One process,
    # two jobs: serving HTTP requests and listening for plan-updated
    # events. That's fine at this scale - a separate worker process (or
    # Celery/RQ) only earns its keep once the aggregation work is heavy
    # enough to need independent scaling.
    thread = threading.Thread(target=_listen, daemon=True)
    thread.start()
