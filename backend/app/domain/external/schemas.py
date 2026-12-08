from typing import Any, Literal

from pydantic import BaseModel, Field


class ToolRequest(BaseModel):
    query: str = Field(min_length=1, max_length=500)
    parameters: dict[str, Any] = Field(default_factory=dict)


class ToolSource(BaseModel):
    name: str
    url: str | None = None


class ToolResult(BaseModel):
    tool: str
    status: Literal["live", "mock", "unavailable", "not_configured"]
    provider: str
    data: dict[str, Any]
    sources: list[ToolSource] = Field(default_factory=list)
    warning: str | None = None
