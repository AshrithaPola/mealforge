import os

from dotenv import load_dotenv

load_dotenv()

REDIS_URL = os.environ["REDIS_URL"]
RECIPE_SERVICE_URL = os.environ["RECIPE_SERVICE_URL"]
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8002"))
