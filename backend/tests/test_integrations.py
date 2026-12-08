import httpx

from app.core.config import Settings
from app.domain.external.factory import create_tool_registry
from app.domain.external.schemas import ToolRequest
from app.domain.external.tools import LiveMapsTool


def test_mock_tools_are_registered_and_clearly_labeled() -> None:
    settings = Settings(
        external_provider_mode="mock",
        jwt_access_secret="test-access-secret-that-is-at-least-32-characters",
        jwt_refresh_secret="test-refresh-secret-that-is-at-least-32-characters",
    )
    registry = create_tool_registry(settings)
    assert registry.names() == [
        "accommodation_search",
        "destination_search",
        "maps_places",
        "weather",
    ]
    result = registry.invoke(
        "destination_search",
        ToolRequest(query="Rome", parameters={"interests": ["history"]}),
    )
    assert result.status == "mock"
    assert result.provider
    assert "Mock" in result.warning


def test_live_maps_tool_validates_and_normalizes_response() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert "nominatim" in str(request.url)
        return httpx.Response(
            200,
            json=[{
                "display_name": "Paris, France",
                "lat": "48.8566",
                "lon": "2.3522",
                "osm_type": "relation",
                "osm_id": "7444",
            }],
        )

    settings = Settings(
        external_provider_mode="live",
        maps_api_base_url="https://nominatim.openstreetmap.org",
        external_max_retries=0,
        jwt_access_secret="test-access-secret-that-is-at-least-32-characters",
        jwt_refresh_secret="test-refresh-secret-that-is-at-least-32-characters",
    )
    client = httpx.Client(transport=httpx.MockTransport(handler))
    result = LiveMapsTool(settings, client).execute(ToolRequest(query="Paris"))
    assert result.status == "live"
    assert result.data["places"][0]["latitude"] == "48.8566"
    assert result.sources[0].name == "OpenStreetMap"


def test_live_maps_tool_retries_rate_limited_request() -> None:
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return httpx.Response(429, headers={"Retry-After": "0"})
        return httpx.Response(
            200,
            json=[{
                "display_name": "Tokyo, Japan",
                "lat": "35.6762",
                "lon": "139.6503",
                "osm_type": "relation",
                "osm_id": "1543125",
            }],
        )

    settings = Settings(
        external_provider_mode="live",
        maps_api_base_url="https://nominatim.openstreetmap.org",
        external_max_retries=1,
        jwt_access_secret="test-access-secret-that-is-at-least-32-characters",
        jwt_refresh_secret="test-refresh-secret-that-is-at-least-32-characters",
    )
    client = httpx.Client(transport=httpx.MockTransport(handler))
    result = LiveMapsTool(settings, client).execute(ToolRequest(query="Tokyo"))
    assert attempts == 2
    assert result.status == "live"


def test_accommodation_tool_reports_not_configured_in_live_mode() -> None:
    settings = Settings(
        external_provider_mode="live",
        accommodation_api_base_url="",
        accommodation_api_key="",
        external_max_retries=0,
        jwt_access_secret="test-access-secret-that-is-at-least-32-characters",
        jwt_refresh_secret="test-refresh-secret-that-is-at-least-32-characters",
    )
    registry = create_tool_registry(settings)
    result = registry.invoke(
        "accommodation_search",
        ToolRequest(query="Rome"),
    )
    assert result.status == "not_configured"
    assert result.data["accommodations"] == []
