from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from backend import dispatch, reports, resources, security
from backend.db import DB

app = FastAPI(title="Relay | Disaster response simulation", version="1.0.0")
for module in (security, reports, dispatch, resources):
    app.include_router(module.router)


@app.middleware("http")
async def same_origin(request: Request, call_next):
    # Cross-site forms cannot send this custom header. Do not enable cross-origin writes.
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        if request.headers.get("X-Relay") != "1" or request.headers.get("sec-fetch-site") == "cross-site":
            return JSONResponse({"detail": "Same-origin request required"}, status_code=403)
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response


@app.get("/api/health")
def health(db: DB):
    db.execute("SELECT 1 FROM nodes LIMIT 1")
    return {"status": "ok", "simulation": True}


dist = Path(__file__).resolve().parents[1] / "frontend" / "dist"
if dist.is_dir():
    app.mount("/", StaticFiles(directory=dist, html=True), name="ui")
