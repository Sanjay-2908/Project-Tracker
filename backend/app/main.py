from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse

from .routers import activities, links, personal, projects, users

app = FastAPI(title="Project Tracker", docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def protect(request: Request, call_next):
    # Browsers cannot add this header cross-site without a CORS preflight, which we never allow.
    if (request.url.path.startswith("/api/") and request.method not in ("GET", "HEAD", "OPTIONS")
            and request.headers.get("x-requested-with") != "tracker"):
        return JSONResponse({"detail": "Request blocked"}, status_code=403)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


for module in (users, projects, activities, links, personal):
    app.include_router(module.router)

DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


@app.get("/{path:path}")
def web(path: str):
    """Serve the built interface; unknown page paths fall back to index.html."""
    if path.startswith("api/") or not DIST.is_dir():
        return JSONResponse({"detail": "Not found"}, status_code=404)
    file = (DIST / path).resolve()
    if path and file.is_file() and file.is_relative_to(DIST):
        return FileResponse(file)
    return FileResponse(DIST / "index.html")
