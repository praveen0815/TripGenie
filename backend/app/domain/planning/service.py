import json

import httpx
from pydantic import ValidationError

from app.core.config import Settings
from app.domain.planning.provider import LLMProvider
from app.domain.planning.schemas import (
    PlanningDraftRequest,
    TravelPlanningDraft,
    TravelUnderstanding,
    TravelUnderstandingRequest,
)


class PlanningService:
    def __init__(self, provider: LLMProvider) -> None:
        self.provider = provider

    def _messages(self, payload: TravelUnderstandingRequest) -> list[dict]:
        messages = [
            {"role": message.role, "content": message.content}
            for message in payload.conversation
        ]
        messages.append({"role": "user", "content": payload.request})
        return messages

    def understand(self, payload: TravelUnderstandingRequest) -> TravelUnderstanding:
        system_prompt = (
            "Extract structured travel requirements. Return valid JSON only. "
            "Do not infer live prices, availability, opening hours, or real-time facts. "
            "If a field is absent, use null or an empty array and list it in missing_fields."
        )
        response_schema = {
            "type": "object",
            "properties": {
                "destination": {"type": ["string", "null"]},
                "destinations": {"type": "array", "items": {"type": "string"}},
                "budget": {"type": "object"},
                "duration_days": {"type": ["integer", "null"]},
                "travelers": {"type": ["integer", "null"]},
                "interests": {"type": "array", "items": {"type": "string"}},
                "pace": {"type": "string", "enum": ["relaxed", "balanced", "fast"]},
                "accommodation_type": {"type": "string"},
                "transportation": {"type": "array", "items": {"type": "string"}},
                "dietary_requirements": {"type": "array", "items": {"type": "string"}},
            },
        }
        try:
            raw = self.provider.generate_json(system_prompt, self._messages(payload), response_schema)
        except RuntimeError:
            raise
        except httpx.HTTPStatusError as exc:
            raise RuntimeError(f"LLM provider returned HTTP {exc.response.status_code}") from exc
        except (httpx.RequestError, json.JSONDecodeError, KeyError, TypeError) as exc:
            raise RuntimeError("LLM provider returned invalid or unavailable output.") from exc

        raw.setdefault("destination", None)
        raw.setdefault("destinations", [])
        raw.setdefault("budget", {})
        raw.setdefault("duration_days", None)
        raw.setdefault("travelers", raw.get("travellers"))
        raw.setdefault("missing_fields", [])
        try:
            understanding = TravelUnderstanding.model_validate(raw)
        except ValidationError as exc:
            raise RuntimeError("LLM provider output did not match the required schema.") from exc

        missing = []
        if not understanding.destinations and not understanding.destination:
            missing.append("destination")
        if understanding.duration_days is None:
            missing.append("duration_days")
        if understanding.travelers is None:
            missing.append("travelers")
        understanding.missing_fields = missing
        return understanding

    def draft(self, payload: PlanningDraftRequest) -> TravelPlanningDraft:
        understanding = self.understand(payload)
        if understanding.missing_fields:
            raise ValueError(
                "Missing required travel details: " + ", ".join(understanding.missing_fields)
            )

        destination = understanding.destination or (
            understanding.destinations[0] if understanding.destinations else "the requested destination"
        )
        if getattr(self.provider, "name", "") == "mock":
            days = []
            for day_number in range(1, understanding.duration_days + 1):
                activities = [
                    "Explore a locally suitable landmark",
                    "Have a meal at a neighborhood restaurant",
                    "Leave time for rest and flexible discovery",
                ]
                days.append({
                    "day_number": day_number,
                    "theme": f"{destination} discovery day {day_number}",
                    "suggested_activities": activities,
                    "assumptions": [
                        "This is a non-live draft; verify hours and availability.",
                    ],
                })
            return TravelPlanningDraft(
                title=f"{destination} {understanding.duration_days}-day plan",
                provider="mock",
                model=self.provider.model,
                destination_summary=destination,
                duration_days=understanding.duration_days,
                budget_summary=(
                    f"{understanding.budget.amount} {understanding.budget.currency}"
                    if understanding.budget.amount and understanding.budget.currency
                    else "No fixed budget provided"
                ),
                travelers=understanding.travelers,
                pace=understanding.pace,
                interests=understanding.interests,
                assumptions=[
                    "No live prices or availability were used.",
                    "The draft requires user review before booking.",
                ],
                days=days,
            )

        system_prompt = (
            "Create a safe structured travel planning draft. Return valid JSON only. "
            "Do not invent live prices, availability, opening hours, or booking conditions. "
            "Mark uncertain details as assumptions."
        )
        raw_request = {
            "destination": understanding.destination or understanding.destinations,
            "duration_days": understanding.duration_days,
            "travelers": understanding.travelers,
            "budget": understanding.budget.model_dump(mode="json"),
            "interests": understanding.interests,
            "pace": understanding.pace,
        }
        raw = self.provider.generate_json(
            system_prompt,
            [{"role": "user", "content": json.dumps(raw_request)}],
            {"type": "object"},
        )
        raw.setdefault("title", f"{destination} travel draft")
        raw.setdefault("provider", self.provider.name)
        raw.setdefault("model", self.provider.model)
        raw.setdefault("destination_summary", destination)
        raw.setdefault("duration_days", understanding.duration_days)
        raw.setdefault("travelers", understanding.travelers)
        raw.setdefault("pace", understanding.pace)
        raw.setdefault("interests", understanding.interests)
        raw.setdefault("assumptions", ["No live travel data was verified."])
        raw.setdefault("days", [])
        try:
            return TravelPlanningDraft.model_validate(raw)
        except ValidationError as exc:
            raise RuntimeError("LLM provider planning output did not match the required schema.") from exc
