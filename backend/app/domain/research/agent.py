from app.domain.external.registry import ToolRegistry
from app.domain.external.schemas import ToolRequest
from app.domain.research.schemas import (
    DestinationResearchRequest,
    DestinationResearchResult,
    ResearchItem,
)


class DestinationResearchAgent:
    """LangGraph-compatible state-node style agent."""

    def __init__(self, registry: ToolRegistry) -> None:
        self.registry = registry

    def _node_understand(self, payload: DestinationResearchRequest) -> dict:
        interests = payload.interests or ["general_sightseeing"]
        categories = list(dict.fromkeys(interests))
        return {
            "destination": payload.destination.strip(),
            "categories": categories,
            "include_weather": payload.include_weather,
            "include_accommodation": payload.include_accommodation,
        }

    def _node_search(self, state: dict) -> dict:
        destination_request = ToolRequest(
            query=state["destination"],
            parameters={"interests": state["categories"]},
        )
        results = {
            "destination": self.registry.invoke("destination_search", destination_request),
            "places": self.registry.invoke(
                "maps_places",
                ToolRequest(query=state["destination"], parameters={"category": "sightseeing"}),
            ),
        }
        if state["include_weather"]:
            results["weather"] = self.registry.invoke(
                "weather",
                ToolRequest(query=state["destination"]),
            )
        if state["include_accommodation"]:
            results["accommodation"] = self.registry.invoke(
                "accommodation_search",
                ToolRequest(query=state["destination"]),
            )
        return results

    def _node_categorize(self, search_results: dict, state: dict) -> DestinationResearchResult:
        places_result = search_results["places"]
        destination_result = search_results["destination"]
        places = places_result.data.get("places", [])
        attractions = []
        sightseeing = []
        for place in places:
            item = ResearchItem(
                name=str(place.get("name", "Unnamed place")),
                category=str(place.get("category", "sightseeing")),
                source_url=place.get("source_url"),
            )
            attractions.append(item)
            sightseeing.append(item)

        interests = set(state["categories"])
        local_experiences = []
        food = []
        if "food" in interests or "culture" in interests:
            food.append(ResearchItem(
                name=f"Local food experience in {state['destination']}",
                category="food",
                description="Seek independently verified local restaurants or markets.",
            ))
        if interests:
            local_experiences.append(ResearchItem(
                name=f"{state['destination']} local experience",
                category=",".join(sorted(interests)),
                description="Review current local listings before confirming details.",
            ))

        statuses = {destination_result.status, places_result.status}
        if "live" in statuses:
            status = "live" if statuses == {"live"} else "partial"
        elif "mock" in statuses:
            status = "mock"
        else:
            status = "unavailable"

        missing = []
        sources = []
        for result in search_results.values():
            if hasattr(result, "sources"):
                sources.extend([source.model_dump() for source in result.sources])
            if result.status in ("mock", "unavailable", "not_configured"):
                missing.append(f"{result.tool}: {result.warning or result.status}")

        weather_result = search_results.get("weather")
        accommodation_result = search_results.get("accommodation")
        return DestinationResearchResult(
            destination=state["destination"],
            status=status,
            summary=f"Research findings for {state['destination']} grouped by traveler interests.",
            attractions=attractions,
            sightseeing_locations=sightseeing,
            local_experiences=local_experiences,
            food=food,
            categories=state["categories"],
            sources=sources,
            weather=weather_result.model_dump() if weather_result else None,
            accommodations=accommodation_result.model_dump() if accommodation_result else None,
            missing_or_unreliable=missing,
        )

    def run(self, payload: DestinationResearchRequest) -> DestinationResearchResult:
        state = self._node_understand(payload)
        search_results = self._node_search(state)
        return self._node_categorize(search_results, state)
