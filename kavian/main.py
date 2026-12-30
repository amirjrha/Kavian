import asyncio
import logging
import os
import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from . import VERSION, auth, ops, service
from .db import Store
from .security import Throttle, secret

WEB = Path(__file__).resolve().parents[1] / "web"


def resources(state, home=None, url=None):
    state.home = Path(home or os.environ.get("KAVIAN_HOME", "./state")).absolute()
    state.home.mkdir(mode=0o700, exist_ok=True, parents=True)
    state.cipher = secret(state.home)
    state.store = Store(
        url or os.environ.get("DATABASE_URL") or "sqlite:///" + (state.home / "kavian.sqlite3").as_posix()
    )
    return state


def create_app(home=None, url=None, secure=None):
    @asynccontextmanager
    async def lifetime(app):
        resources(app.state, home, url)
        app.state.serial = asyncio.Lock()
        app.state.busy = threading.Lock()
        app.state.rate = Throttle()
        app.state.jobs = {}
        app.state.release = {}
        app.state.secure = secure if secure is not None else os.environ.get("KAVIAN_SECURE", "1") == "1"
        yield
        app.state.store.close()

    app = FastAPI(
        title="Kavian Panel",
        version=VERSION,
        lifespan=lifetime,
        docs_url=None,
        redoc_url=None,
        openapi_url="/api/v1/openapi.json",
        redirect_slashes=False,
    )

    @app.middleware("http")
    async def protect(req: Request, next):
        def error(n):
            return JSONResponse({"detail": "request_denied"}, status_code=n)

        if req.method not in ("GET", "HEAD"):
            if req.headers.get("x-kavian") != "1" or req.headers.get("sec-fetch-site", "same-origin") not in {
                "none",
                "same-origin",
            }:
                return error(403)
            if req.headers.get("origin") and req.headers.get("origin") != str(req.base_url).rstrip("/"):
                return error(403)
            if req.headers.get("transfer-encoding"):
                return error(411)
            size = req.headers.get("content-length", "0")
            if not size.isdecimal() or len(size) > 9 or int(size) > 1048576:
                return error(413)
            if int(size) > 0 and req.headers.get("content-type", "").split(";")[0] != "application/json":
                return error(415)
        try:
            if req.url.path.startswith("/api/"):
                req.app.state.rate.hit(("general", req.client.host), 900)
            res = await next(req)
        except Exception as ex:
            if getattr(ex, "status_code", 0) == 429:
                return error(429)
            logging.error("Request failed (%s)", type(ex).__name__)
            return error(500)
        res.headers.update(
            {
                "cache-control": "private, max-age=600"
                if req.url.path.startswith("/assets/")
                else "no-store",
                "x-content-type-options": "nosniff",
                "referrer-policy": "no-referrer",
                "x-frame-options": "DENY",
                "content-security-policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; form-action 'self'; object-src 'none'; base-uri 'none'",
                "permissions-policy": "geolocation=(), microphone=(), camera=()",
            }
        )
        return res

    @app.exception_handler(RequestValidationError)
    async def invalid(req, e):
        return JSONResponse({"detail": "invalid_data"}, 422)

    @app.exception_handler(IntegrityError)
    async def conflict(req, e):
        return JSONResponse({"detail": "conflict"}, 409)

    @app.get("/health")
    def health():
        return {"version": VERSION}

    @app.get("/ready")
    def ready(req: Request):
        with req.app.state.store.engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"ready": True, "version": VERSION}

    @app.get("/", include_in_schema=False)
    def home_page():
        return RedirectResponse("/dashboard/")

    @app.get("/dashboard/", include_in_schema=False)
    def ui():
        return FileResponse(WEB / "index.html")

    app.mount("/assets", StaticFiles(directory=WEB), name="assets")
    for router in (auth.router, service.router, ops.router, service.external):
        app.include_router(router)
    return app


app = create_app()
