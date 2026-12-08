from decimal import Decimal
from typing import Callable

from app.core.config import Settings
from app.domain.agents.accommodation import AccommodationAgent
from app.domain.agents.itinerary import ItineraryAgent
from app.domain.agents.schemas import CombinedTravelPlanRequest
from app.domain.budget.agent import TravelBudgetAgent
from app.domain.budget.schemas import TravelBudgetRequest
from app.domain.external.factory import create_tool_registry
from app.domain.external.schemas import ToolRequest
from app.domain.orchestration.schemas import AgentExecution, TravelPlanState
from app.domain.research.agent import DestinationResearchAgent
from app.domain.research.schemas import DestinationResearchRequest
from app.domain.rag.service import RAGService


class TravelCoordinator:
    """LangGraph-compatible coordinator with named state nodes and conditional routing."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.registry = create_tool_registry(settings)

    def _run_node(
        self,
        state: TravelPlanState,
        agent_name: str,
        node: Callable[[], dict | None],
        fallback: Callable[[], dict | None] | None = None,
    ) -> dict | None:
        last_error = None
        for attempt in range(1, 3):
            try:
                result = node()
                state.intermediate.append(AgentExecution(
                    agent=agent_name,
                    status="succeeded",
                    attempts=attempt,
                    result=result,
                ))
                return result
            except Exception as exc:
                last_error = str(exc)
                state.errors.append(f"{agent_name} attempt {attempt}: {last_error}")
        if fallback is not None:
            try:
                result = fallback()
                state.intermediate.append(AgentExecution(
                    agent=agent_name,
                    status="fallback",
                    attempts=2,
                    result=result,
                ))
                return result
            except Exception as exc:
                state.errors.append(f"{agent_name} fallback failed: {exc}")
        state.intermediate.append(AgentExecution(
            agent=agent_name,
            status="failed",
            attempts=2,
            error=last_error,
        ))
        return None

    def research_node(self, state: TravelPlanState) -> dict | None:
        request = state.request
        return DestinationResearchAgent(self.registry).run(
            DestinationResearchRequest(
                destination=request.destination,
                interests=request.interests,
                include_weather=False,
                include_accommodation=False,
            )
        ).model_dump(mode="json")

    def weather_node(self, state: TravelPlanState) -> dict | None:
        result = self.registry.invoke(
            "weather",
            ToolRequest(query=state.request.destination),
        )
        return result.model_dump(mode="json")

    def budget_node(self, state: TravelPlanState) -> dict | None:
        request = state.request
        budget_request = TravelBudgetRequest(
            total_budget=request.budget or Decimal("1000"),
            currency=request.currency,
            duration_days=request.duration_days,
            travelers=request.travelers,
        )
        return TravelBudgetAgent().estimate(budget_request).model_dump(mode="json")

    def itinerary_node(self, state: TravelPlanState) -> dict | None:
        return ItineraryAgent().run(state.request).model_dump(mode="json")

    def accommodation_node(self, state: TravelPlanState) -> dict | None:
        return AccommodationAgent(self.settings).run(state.request).model_dump(mode="json")

    def review_node(self, state: TravelPlanState) -> dict:
        required = {
            "destination": bool(state.request.destination),
            "duration": state.request.duration_days > 0,
            "travelers": state.request.travelers > 0,
            "itinerary": state.itinerary is not None,
            "budget": state.budget is not None,
        }
        valid = all(required.values())
        state.status = "validated" if valid and not state.errors else ("partial" if valid else "failed")
        return {
            "valid": valid,
            "status": state.status,
            "checks": required,
        }

    def run(self, request: CombinedTravelPlanRequest) -> TravelPlanState:
        state = TravelPlanState(request=request)
        try:
            retrieval = RAGService(self.settings).retrieve(
                f"{request.destination} travel guide {request.duration_days} days",
                limit=5,
            )
            state.retrieved_context = [
                document.model_dump(mode="json")
                for document in retrieval.documents
            ]
            state.intermediate.append(AgentExecution(
                agent="rag",
                status="succeeded" if retrieval.documents else "skipped",
                attempts=1,
                result={"status": retrieval.status, "document_count": len(retrieval.documents)},
            ))
        except Exception as exc:
            state.errors.append(f"rag retrieval: {exc}")
            state.intermediate.append(AgentExecution(
                agent="rag",
                status="fallback",
                attempts=1,
                error=str(exc),
            ))

        state.research = self._run_node(
            state,
            "destination_research",
            lambda: self.research_node(state),
            lambda: {"destination": request.destination, "status": "unavailable", "summary": "Research unavailable; continue with a fallback plan."},
        )
        state.weather = self._run_node(
            state,
            "weather",
            lambda: self.weather_node(state),
        )
        state.budget = self._run_node(
            state,
            "budget",
            lambda: self.budget_node(state),
        )
        state.itinerary = self._run_node(
            state,
            "itinerary",
            lambda: self.itinerary_node(state),
        )
        if state.budget is not None:
            state.accommodation = self._run_node(
                state,
                "accommodation",
                lambda: self.accommodation_node(state),
            )
        else:
            state.intermediate.append(AgentExecution(
                agent="accommodation",
                status="skipped",
                attempts=1,
                error="Accommodation search skipped because budget analysis failed.",
            ))

        review = self.review_node(state)
        state.intermediate.append(AgentExecution(
            agent="review",
            status="succeeded" if review["valid"] else "failed",
            attempts=1,
            result=review,
        ))
        return state
