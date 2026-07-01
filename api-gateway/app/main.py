from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.config import PLANNER_SERVICE_URL, RECIPE_SERVICE_URL

# The gateway is the ONLY service the frontend talks to. It doesn't know
# about recipes or plans - it just knows that anything under /recipes
# belongs to recipe-service and anything under /plans belongs to
# planner-service, and forwards the request as-is. This is what lets each
# backend service move (change port, get replaced, scale out) without the
# frontend ever needing to know.
SERVICE_ROUTES = {
    "recipes": RECIPE_SERVICE_URL,
    "plans": PLANNER_SERVICE_URL,
}

HOP_BY_HOP_REQUEST_HEADERS = {"host", "content-length"}
HOP_BY_HOP_RESPONSE_HEADERS = {"content-encoding", "transfer-encoding", "content-length", "connection"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.client = httpx.AsyncClient()
    yield
    await app.state.client.aclose()


app = FastAPI(title="api-gateway", lifespan=lifespan)

# The frontend is served on its own origin (e.g. http://localhost:3000)
# and calls this gateway on http://localhost:8000 - different port means
# different origin as far as the browser is concerned, so it blocks the
# request unless the server explicitly allows it. Restricted to the
# frontend's own origin rather than "*" since this will carry real
# requests once auth is added later.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.api_route("/{full_path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def proxy(full_path: str, request: Request):
    service_name = full_path.split("/", 1)[0]
    base_url = SERVICE_ROUTES.get(service_name)
    if base_url is None:
        raise HTTPException(status_code=404, detail=f"No service handles /{full_path}")

    upstream_url = f"{base_url}/{full_path}"
    body = await request.body()
    client: httpx.AsyncClient = request.app.state.client

    try:
        upstream_response = await client.request(
            request.method,
            upstream_url,
            params=request.query_params,
            content=body,
            headers={k: v for k, v in request.headers.items() if k.lower() not in HOP_BY_HOP_REQUEST_HEADERS},
            timeout=10.0,
        )
    except httpx.ConnectError as exc:
        raise HTTPException(status_code=502, detail=f"{service_name} service is unreachable") from exc

    return Response(
        content=upstream_response.content,
        status_code=upstream_response.status_code,
        headers={k: v for k, v in upstream_response.headers.items() if k.lower() not in HOP_BY_HOP_RESPONSE_HEADERS},
    )
