# MealForge — Phase 0 (local, no Docker)

A microservices system for browsing recipes, planning a week of meals, and
auto-generating a shopping list. Phase 0 goal: run everything directly on
your machine (no containers) so the moving parts are visible before Phase 1
wraps them in Docker.

## Architecture

```
frontend (static HTML/JS, :3000)
   |
   v
api-gateway (:8000) --- reverse proxy, single entry point
   |                \
   v                 v
recipe-service (:8001)   planner-service (:8002)
   |                          |
   v                          v
Postgres (:5432)          Redis (:6379)
                               |
                    background thread subscribes to
                    the "plan-updated" pub/sub channel,
                    fetches recipe data from recipe-service,
                    writes the aggregated shopping list back to Redis
```

Each backend service (`api-gateway`, `recipe-service`, `planner-service`) is
its own folder with its own virtual environment, `requirements.txt`, and
`.env`. Nothing is shared between them at runtime — the only thing they
share is the network calls they make to each other over HTTP.

## Prerequisites

- Python 3.12+ (check with `python --version`)
- WSL2 with Ubuntu, running Postgres and Redis (see below)

### Postgres and Redis (WSL2 Ubuntu)

We run Postgres and Redis inside WSL2 rather than natively on Windows so
they behave like the Linux environment they'll eventually run in as
containers. WSL2 forwards `localhost:5432` and `localhost:6379` to Windows
automatically, so services on Windows connect to them exactly like they
would to any local service.

Installed via:
```bash
sudo apt-get update
sudo apt-get install -y postgresql redis-server
```

Database/role created via:
```bash
sudo -u postgres psql -c "CREATE USER mealforge WITH PASSWORD 'mealforge';"
sudo -u postgres psql -c "CREATE DATABASE mealforge OWNER mealforge;"
```

**Every time you start a fresh WSL/Windows session**, start both services
(they don't auto-start on boot):
```bash
sudo service postgresql start
sudo service redis-server start
```

**If a service on Windows suddenly can't reach Postgres or Redis** (connection
refused, even though `sudo service ... status` looks fine in WSL), WSL2's
localhost-forwarding relay has gotten into a bad state. Fix:
```powershell
wsl --shutdown
```
then restart Postgres/Redis in a fresh WSL terminal as above. This is a WSL2
networking quirk, not a bug in the app.

> Note: if you have a *native* Windows Postgres install (e.g.
> `postgresql-x64-*` in Services), it will fight WSL2 for port 5432 since
> both try to bind it. Keep the native one stopped/disabled if you're not
> using it for something else.

## One-time setup

Each service gets its own virtual environment, created from that service's
folder:

```powershell
cd recipe-service
python -m venv venv
.\venv\Scripts\pip.exe install -r requirements.txt

cd ..\planner-service
python -m venv venv
.\venv\Scripts\pip.exe install -r requirements.txt

cd ..\api-gateway
python -m venv venv
.\venv\Scripts\pip.exe install -r requirements.txt
```

**Why one venv per service, not one shared venv?** Each service has its own
`requirements.txt` with its own dependency versions. In a real deployment
each service ships as its own container image with only what it needs —
recipe-service doesn't need `redis`, planner-service doesn't need
`psycopg2`. Separate venvs mirror that isolation locally, and mean
upgrading a dependency in one service can never silently break another.

**Why `.env` files instead of hardcoding config in the code?** Connection
strings, ports, and (later) real secrets differ between your machine, a
teammate's machine, and production — and should never be committed to git
(`.env` is in each service's `.gitignore`; only `.env.example` is tracked).
Reading config from the environment at startup means the same code runs
everywhere; only the `.env` file changes.

**Why `requirements.txt` is fully pinned (`fastapi==0.139.0`, not
`fastapi>=0.139`)?** So that `pip install -r requirements.txt` installs the
exact same versions today, next month, or on a teammate's machine —
"works on my machine" shouldn't depend on when you happened to run `pip
install`. These were generated with `pip freeze` after installing directly,
which is why transitive dependencies (packages *your* dependencies need)
are pinned too, not just the ones you `pip install`ed by name.

## Running the services

Each runs in its own terminal, from its own folder, with its own venv:

```powershell
# Terminal 1
cd recipe-service
.\venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8001

# Terminal 2
cd planner-service
.\venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8002

# Terminal 3
cd api-gateway
.\venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000

# Terminal 4 (frontend - just static files, Python's built-in server is enough)
cd frontend
python -m http.server 3000
```

Then open **http://localhost:3000** in a browser.

## Verifying each service works

```powershell
# recipe-service directly
Invoke-RestMethod http://localhost:8001/health

# planner-service directly
Invoke-RestMethod http://localhost:8002/health

# gateway (proxies to both of the above)
Invoke-RestMethod http://localhost:8000/health
```

Create a recipe **through the gateway** (not recipe-service directly — the
frontend never talks to recipe-service or planner-service directly, and
neither should your manual tests):

```powershell
$body = @{
  title = "Pancakes"
  servings = 4
  ingredients = @(
    @{ name = "flour"; quantity = 2; unit = "cup" },
    @{ name = "egg"; quantity = 2; unit = "unit" }
  )
  steps = @("Mix", "Cook")
  tags = @("breakfast")
} | ConvertTo-Json -Depth 5
Invoke-RestMethod -Uri http://localhost:8000/recipes -Method Post -Body $body -ContentType "application/json"
```

Assign it to a day of a week's plan:

```powershell
$assignBody = @{ recipe_ids = @(1) } | ConvertTo-Json
Invoke-RestMethod -Uri "http://localhost:8000/plans/2026-W27/days/monday" -Method Put -Body $assignBody -ContentType "application/json"
```

Wait a couple seconds (the shopping list is generated asynchronously by a
background thread in planner-service, not inline in the request), then:

```powershell
Invoke-RestMethod -Uri "http://localhost:8000/plans/2026-W27/shopping-list"
```

You should see the pancake ingredients aggregated into a shopping list.

## Project layout

```
mealforge/
  api-gateway/       FastAPI reverse proxy - single entry point
    app/
      main.py         routes + proxy logic
      config.py        loads .env
    requirements.txt
    .env / .env.example
    venv/              (gitignored)
  recipe-service/    FastAPI + Postgres - recipe CRUD
    app/
      main.py          routes
      models.py        SQLAlchemy Recipe model
      schemas.py       Pydantic request/response shapes
      database.py      engine/session setup
      config.py
    requirements.txt
    .env / .env.example
    venv/
  planner-service/   FastAPI + Redis - weekly plan + shopping list
    app/
      main.py          routes
      worker.py        background pub/sub subscriber + aggregation
      redis_client.py
      schemas.py
      config.py
    requirements.txt
    .env / .env.example
    venv/
  frontend/          plain HTML/JS/CSS, no build step
    index.html
    app.js
    style.css
```

Each service folder is self-contained on purpose: it's what lets each one
get its own Dockerfile in Phase 1 without restructuring anything.
