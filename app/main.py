from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.v1 import auth, components, meta, workflows
from app.core.cache import llm_cache
from app.core.config import settings
from app.core.database import close_mongo_connection, connect_to_mongo
from app.core.errors import register_error_handlers
from app.utils.logger import logger

STATIC_DIR = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.set_level(settings.LOG_LEVEL)
    await connect_to_mongo()
    await llm_cache.connect()
    logger.info(f"{settings.PROJECT_NAME} {settings.PROJECT_VERSION} started")
    yield
    await llm_cache.close()
    await close_mongo_connection()


def create_app(use_lifespan: bool = True) -> FastAPI:
    app = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.PROJECT_VERSION,
        description="Build AI workflows as graphs of nodes (prompt templates, LLM calls, text and JSON "
        "steps) and run them with a step-by-step trace.",
        lifespan=lifespan if use_lifespan else None,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=False,  # auth uses a Bearer header, not cookies
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_error_handlers(app)

    for router in (meta.router, auth.router, components.router, workflows.router):
        app.include_router(router, prefix=settings.API_V1_STR)

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/", include_in_schema=False)
    async def ui():
        return FileResponse(STATIC_DIR / "index.html")

    return app


app = create_app()
