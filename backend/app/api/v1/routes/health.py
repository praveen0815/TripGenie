from fastapi import APIRouter, Request

from app.api.v1.schemas.health import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health/live", response_model=HealthResponse)
async def liveness(request: Request) -> HealthResponse:
    return HealthResponse(
        status="alive",
        app=request.app.state.settings.app_name,
        version=request.app.state.settings.app_version,
    )


@router.get("/health/ready", response_model=HealthResponse)
async def readiness(request: Request) -> HealthResponse:
    return HealthResponse(
        status="ready",
        app=request.app.state.settings.app_name,
        version=request.app.state.settings.app_version,
    )
