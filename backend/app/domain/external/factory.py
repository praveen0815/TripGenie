import httpx

from app.core.config import Settings
from app.domain.external.registry import ToolRegistry
from app.domain.external.tools import (
    LiveAccommodationTool,
    LiveDestinationTool,
    LiveMapsTool,
    LiveWeatherTool,
    MockAccommodationTool,
    MockDestinationTool,
    MockMapsPlacesTool,
    MockWeatherTool,
)


def create_tool_registry(settings: Settings, client: httpx.Client | None = None) -> ToolRegistry:
    registry = ToolRegistry()
    mode = settings.external_provider_mode.strip().lower()
    if mode == "live":
        registry.register(LiveDestinationTool(settings, client))
        registry.register(LiveMapsTool(settings, client))
        registry.register(LiveWeatherTool(settings, client))
        registry.register(LiveAccommodationTool(settings, client))
    else:
        registry.register(MockDestinationTool(settings, client))
        registry.register(MockMapsPlacesTool(settings, client))
        registry.register(MockWeatherTool(settings, client))
        registry.register(MockAccommodationTool(settings, client))
    return registry
