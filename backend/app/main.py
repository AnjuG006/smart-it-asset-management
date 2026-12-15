import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from .config import settings
from .deps import DB
from .errors import register_error_handlers
from .responses import ok
from .routers import assets, dashboard, employees, subscriptions

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="Smart IT Asset & Subscription Management API",
    version="1.0.0",
    description="Success: `{success, data, message}`. Errors: `{success, error: {code, message, details}}`.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Content-Type"],
)
register_error_handlers(app)

for module in (employees, assets, subscriptions, dashboard):
    app.include_router(module.router)


@app.get("/health", tags=["Health"])
def health(db: DB):
    db.execute(text("SELECT 1"))
    return ok({"status": "ok"})
