import redis

from app.config import REDIS_URL

# decode_responses=True means values come back as str instead of bytes -
# one less thing to think about everywhere else in the service.
redis_client = redis.from_url(REDIS_URL, decode_responses=True)

PLAN_UPDATED_CHANNEL = "plan-updated"

DAYS_OF_WEEK = [
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
]


def plan_key(week_id: str) -> str:
    return f"plan:{week_id}"


def shopping_list_key(week_id: str) -> str:
    return f"shopping-list:{week_id}"
