from app.domain.agents.schemas import (
    CombinedTravelPlanRequest,
    ItineraryActivity,
    ItineraryDay,
    ItineraryPlan,
)


class ItineraryAgent:
    def run(self, payload: CombinedTravelPlanRequest) -> ItineraryPlan:
        days: list[ItineraryDay] = []
        for day_number in range(1, payload.duration_days + 1):
            interest = payload.interests[(day_number - 1) % len(payload.interests)] if payload.interests else "sightseeing"
            activities = [
                ItineraryActivity(
                    start_time=None,
                    title=f"Morning: explore a {interest} location",
                    location=payload.destination,
                    category="activity",
                    duration_minutes=150,
                    travel_time_minutes=None,
                    notes="Confirm opening hours and travel time before visiting.",
                ),
                ItineraryActivity(
                    time=None,
                    title="Lunch and rest break",
                    location=payload.destination,
                    category="meal",
                    duration_minutes=75,
                ),
                ItineraryActivity(
                    time=None,
                    title="Afternoon local experience",
                    location=payload.destination,
                    category="activity",
                    duration_minutes=120,
                    notes="Choose a nearby venue to avoid an unrealistic schedule.",
                ),
            ]
            if payload.pace == "relaxed" and day_number % 2 == 0:
                activities.append(ItineraryActivity(
                    title="Free-time buffer",
                    location=payload.destination,
                    category="free_time",
                    duration_minutes=120,
                ))
            days.append(ItineraryDay(
                day_number=day_number,
                theme=f"{payload.destination} day {day_number}: {interest}",
                activities=activities,
                breaks_and_meals=["Morning break if needed", "Lunch", "Rest after afternoon activities"],
                location_order=[payload.destination],
            ))
        return ItineraryPlan(
            destination=payload.destination,
            duration_days=payload.duration_days,
            status="draft",
            days=days,
            assumptions=[
                "No live travel times or opening hours were asserted.",
                "Activity locations should be grouped and checked against verified maps data.",
            ],
        )
