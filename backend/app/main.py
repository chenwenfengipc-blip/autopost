"""FastAPI application factory."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.store import seed_data_files


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: seed data files, start scheduler. Shutdown: stop scheduler."""
    # Ensure data directory structure
    settings.DATA_DIR.mkdir(parents=True, exist_ok=True)
    settings.originals_dir.mkdir(parents=True, exist_ok=True)
    settings.processed_dir.mkdir(parents=True, exist_ok=True)
    settings.user_audio_dir.mkdir(parents=True, exist_ok=True)

    # Seed default data files
    await seed_data_files()

    # Start scheduler (import here to avoid circular imports)
    from app.scheduler import start_scheduler
    start_scheduler()

    yield

    # Shutdown
    from app.scheduler import stop_scheduler
    stop_scheduler()


def create_app() -> FastAPI:
    app = FastAPI(
        title="Autopost",
        description="Download & process social media posts",
        version="0.1.0",
        lifespan=lifespan,
    )

    # CORS — allow frontend dev servers
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # API routers — MUST be included before the frontend mount
    from app.routers import (
        accounts,
        posts,
        jobs,
        settings as settings_router,
        audio,
        system,
    )
    app.include_router(system.router, prefix="/api", tags=["System"])
    app.include_router(accounts.router, prefix="/api", tags=["Accounts"])
    app.include_router(posts.router, prefix="/api", tags=["Posts"])
    app.include_router(jobs.router, prefix="/api", tags=["Jobs"])
    app.include_router(settings_router.router, prefix="/api", tags=["Settings"])
    app.include_router(audio.router, prefix="/api", tags=["Audio"])

    # Mount static files (built-in audio)
    static_dir = Path("app/static")
    static_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    # Mount frontend as main static site (goes last — routes take precedence)
    frontend_dir = Path("../frontend")
    if frontend_dir.exists():
        app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")

    return app


# App instance for uvicorn
app = create_app()
