import os

from dotenv import load_dotenv

load_dotenv()

RECIPE_SERVICE_URL = os.environ["RECIPE_SERVICE_URL"]
PLANNER_SERVICE_URL = os.environ["PLANNER_SERVICE_URL"]
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8000"))
