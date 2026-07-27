"""
FastAPI application entry point.

Run with:
    uvicorn app.main:app --reload
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.api.routes import router
from app.core.config import settings
from app.core.scheduler import start_scheduler, stop_scheduler
from app.database.database import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Lifespan (startup / shutdown)
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting %s v%s …", settings.APP_NAME, settings.APP_VERSION)
    init_db()
    start_scheduler()
    yield
    stop_scheduler()
    logger.info("Application shut down cleanly.")


# ---------------------------------------------------------------------------
# App instance
# ---------------------------------------------------------------------------

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "A production-quality Smart Meeting Room Booking System. "
        "Supports 5 rooms, automatic room release via APScheduler, "
        "and a full CRUD REST API."
    ),
    lifespan=lifespan,
)

# CORS — open for development; restrict origins in production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static assets & Jinja2 templates
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")

# API routes (prefixed with /api)
app.include_router(router, prefix="/api")


# ---------------------------------------------------------------------------
# UI & health routes
# ---------------------------------------------------------------------------

@app.get("/", include_in_schema=False)
async def serve_dashboard(request: Request):
    """Serve the single-page dashboard."""
    return templates.TemplateResponse(
        "index.html",
        {
            "request":     request,
            "app_name":    settings.APP_NAME,
            "app_version": settings.APP_VERSION,
        },
    )


@app.get("/health", tags=["System"])
async def health_check():
    """Lightweight liveness probe."""
    return {"status": "ok", "version": settings.APP_VERSION}
