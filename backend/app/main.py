from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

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
