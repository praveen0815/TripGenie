from app.domain.planning.provider import MockLLMProvider
from app.domain.planning.schemas import PlanningDraftRequest, TravelUnderstandingRequest
from app.domain.planning.service import PlanningService


def register_and_login(client, email: str = "planner@example.com") -> dict:
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "a-secure-password"},
    )
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "a-secure-password"},
    )
    assert response.status_code == 200
    return response.json()


def auth_headers(tokens: dict) -> dict:
    return {"Authorization": f"Bearer {tokens['access_token']}"}


def test_mock_provider_extracts_structured_request() -> None:
    service = PlanningService(MockLLMProvider())
    result = service.understand(
        TravelUnderstandingRequest(
            request="Plan a 5 day Tokyo trip for 2 adults with a $3000 USD budget interested in food and culture"
        )
    )
    assert result.destination == "Tokyo"
    assert result.duration_days == 5
    assert result.travelers == 2
    assert result.budget.amount == 3000
    assert result.budget.currency == "USD"
    assert "food" in result.interests
    assert "culture" in result.interests


def test_mock_provider_generates_validated_draft() -> None:
    service = PlanningService(MockLLMProvider())
    draft = service.draft(
        PlanningDraftRequest(
            request="Plan a 3 day Paris trip for 2 people interested in art"
        )
    )
    assert draft.provider == "mock"
    assert draft.duration_days == 3
    assert draft.travelers == 2
    assert len(draft.days) == 3
    assert draft.disclaimer
    assert "No live prices" in " ".join(draft.assumptions)


def test_planning_service_rejects_missing_destination_or_duration() -> None:
    service = PlanningService(MockLLMProvider())
    try:
        service.draft(PlanningDraftRequest(request="Plan a trip for my family"))
    except ValueError as exc:
        assert "destination" in str(exc)
        assert "duration_days" in str(exc)
        assert "travelers" in str(exc)
    else:
        raise AssertionError("Incomplete requests must be rejected")


def test_planning_api_uses_mock_provider_and_requires_auth(client) -> None:
    unauthorized = client.post("/api/v1/planning/understand", json={"request": "5 days in Goa"})
    assert unauthorized.status_code == 401

    tokens = register_and_login(client)
    understood = client.post(
        "/api/v1/planning/understand",
        headers=auth_headers(tokens),
        json={"request": "Plan 4 days in Goa for 2 adults, budget 50000 INR, beach interests"},
    )
    assert understood.status_code == 200
    assert understood.json()["destination"] == "Goa"
    assert understood.json()["duration_days"] == 4

    draft = client.post(
        "/api/v1/planning/draft",
        headers=auth_headers(tokens),
        json={"request": "Plan 4 days in Goa for 2 adults, budget 50000 INR, beach interests"},
    )
    assert draft.status_code == 200
    assert draft.json()["provider"] == "mock"
    assert len(draft.json()["days"]) == 4

    status_response = client.get(
        "/api/v1/planning/providers/status",
        headers=auth_headers(tokens),
    )
    assert status_response.status_code == 200
    assert status_response.json()["provider"] == "mock"
