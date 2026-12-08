from app.core.config import Settings
from app.domain.agents.schemas import CombinedTravelPlanRequest
from app.domain.orchestration.workflow import TravelCoordinator


def test_orchestrator_runs_agents_and_preserves_intermediate_state() -> None:
    settings = Settings(
        external_provider_mode="mock",
        rag_enabled=False,
        jwt_access_secret="test-access-secret-that-is-at-least-32-characters",
        jwt_refresh_secret="test-refresh-secret-that-is-at-least-32-characters",
    )
    request = CombinedTravelPlanRequest(
        destination="Tokyo",
        duration_days=4,
        travelers=2,
        budget=2500,
        currency="USD",
        interests=["food", "culture"],
    )
    state = TravelCoordinator(settings).run(request)
    assert state.status in {"validated", "partial"}
    assert state.research is not None
    assert state.budget is not None
    assert state.itinerary is not None
    assert state.accommodation is not None
    assert state.weather is not None
    agent_names = {step.agent for step in state.intermediate}
    assert {"destination_research", "weather", "budget", "itinerary", "accommodation", "review"} <= agent_names


def test_orchestrator_handles_research_fallback() -> None:
    settings = Settings(
        external_provider_mode="mock",
        rag_enabled=False,
        jwt_access_secret="test-access-secret-that-is-at-least-32-characters",
        jwt_refresh_secret="test-refresh-secret-that-is-at-least-32-characters",
    )
    request = CombinedTravelPlanRequest(
        destination="Paris",
        duration_days=2,
        travelers=1,
        budget=800,
        currency="EUR",
    )
    state = TravelCoordinator(settings).run(request)
    assert state.request.destination == "Paris"
    assert state.status in {"validated", "partial"}
