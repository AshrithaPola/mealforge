import os

from dotenv import load_dotenv

# Loads variables from the .env file sitting next to this service into the
# process environment. Each service loads its OWN .env — that's what keeps
# services independently configurable (different DB, different port) even
# though they all live in the same repo.
load_dotenv()

DATABASE_URL = os.environ["DATABASE_URL"]
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8001"))
