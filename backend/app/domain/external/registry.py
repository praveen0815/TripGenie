from typing import Protocol

from app.domain.external.schemas import ToolRequest, ToolResult


class ExternalTool(Protocol):
    name: str

    def execute(self, request: ToolRequest) -> ToolResult:
        ...


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ExternalTool] = {}

    def register(self, tool: ExternalTool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> ExternalTool:
        tool = self._tools.get(name)
        if tool is None:
            raise KeyError(f"Tool '{name}' is not registered.")
        return tool

    def invoke(self, name: str, request: ToolRequest) -> ToolResult:
        return self.get(name).execute(request)

    def names(self) -> list[str]:
        return sorted(self._tools)
