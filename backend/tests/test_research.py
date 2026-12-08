from app.core.config import Settings
from app.domain.external.factory import create_tool_registry
from app.domain.research.agent import DestinationResearchAgent
from app.domain.research.schemas import DestinationResearchRequest


def test_destination_research_agent_categorizes_mock_results() -> None:
    settings = Settings(
        external_provider_mode="mock",
        jwt_access_secret="test-access-secret-that-is-at-least-32-characters",
        jwt_refresh_secret="test-refresh-secret-that-is-at-least-32-characters",
    )
    registry = create_tool_registry(settings)
    result = DestinationResearchAgent(registry).run(
        DestinationResearchRequest(
            destination="Rome",
            interests=["history", "food"],
            include_weather=True,
            include_accommodation=False,
        )
    )
    assert result.destination == "Rome"
    assert result.status == "mock"
    assert result.categories == ["history", "food"]
    assert result.food
    assert result.local_experiences
    assert "mock" in " ".join(result.missing_or_unreliable).lower()
    assert "not guaranteed" in result.disclaimer


def test_destination_research_handles_missing_destination_fields() -> None:
    settings = Settings(
        external_provider_mode="mock",
        jwt_access_secret="test-access-secret-that-is-at-least-32-characters",
        jwt_refresh_secret="test-refresh-secret-that-is-at-least-32-characters",
    )
    result = DestinationResearchAgent(create_tool_registry(settings)).run(
        DestinationResearchRequest(destination="Unknown location")
    )
    assert result.destination == "Unknown location"
    assert result.status == "mock"
