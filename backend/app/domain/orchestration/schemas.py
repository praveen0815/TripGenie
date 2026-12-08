from typing import Any, Literal

from pydantic import BaseModel, Field

from app.domain.agents.schemas import CombinedTravelPlanRequest


class AgentExecution(BaseModel):
    agent: str
    status: Literal["succeeded", "failed", "skipped", "fallback"]
    attempts: int = Field(default=1, ge=1)
    result: dict[str, Any] | None = None
    error: str | None = None


class TravelPlanState(BaseModel):
    request: CombinedTravelPlanRequest
    research: dict[str, Any] | None = None
    budget: dict[str, Any] | None = None
    itinerary: dict[str, Any] | None = None
    accommodation: dict[str, Any] | None = None
    weather: dict[str, Any] | None = None
    retrieved_context: list[dict[str, Any]] = Field(default_factory=list)
    intermediate: list[AgentExecution] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    status: Literal["draft", "partial", "validated", "failed"] = "draft"
