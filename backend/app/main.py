import logging
import uuid
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.routes.health import router as health_router
from app.api.v1.routes.auth import router as auth_router
from app.api.v1.routes.profile import router as profile_router
from app.api.v1.routes.travel import itinerary_router, router as travel_router
from app.api.v1.routes.planning import router as planning_router
from app.api.v1.routes.integrations import router as integrations_router
from app.api.v1.routes.research import router as research_router
from app.api.v1.routes.budget import router as budget_router
from app.api.v1.routes.agents import router as agents_router
from app.api.v1.routes.orchestration import router as orchestration_router
from app.api.v1.routes.rag import router as rag_router
from app.core.config import get_settings
from app.core.errors import install_error_handlers
from app.core.logging import configure_logging


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.settings = get_settings()
    configure_logging(app.state.settings.log_level)
    app.state.logger = logging.getLogger("tripgenie")
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        lifespan=lifespan,
    )
    app.state.settings = settings
    configure_logging(settings.log_level)
    app.state.logger = logging.getLogger("tripgenie")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    )

    @app.middleware("http")
    async def correlation_middleware(request: Request, call_next):
        correlation_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request.state.correlation_id = correlation_id
        response = await call_next(request)
        response.headers["X-Correlation-ID"] = correlation_id
        app.state.logger.info(
            "HTTP request completed",
            extra={
                "correlation_id": correlation_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
            },
        )
        return response

    install_error_handlers(app)
    app.include_router(health_router)
    app.include_router(health_router, prefix="/api/v1")
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(profile_router, prefix="/api/v1")
    app.include_router(travel_router, prefix="/api/v1")
    app.include_router(itinerary_router, prefix="/api/v1")
    app.include_router(planning_router, prefix="/api/v1")
    app.include_router(integrations_router, prefix="/api/v1")
    app.include_router(research_router, prefix="/api/v1")
    app.include_router(budget_router, prefix="/api/v1")
    app.include_router(agents_router, prefix="/api/v1")
    app.include_router(orchestration_router, prefix="/api/v1")
    app.include_router(rag_router, prefix="/api/v1")
    return app


app = create_app()
