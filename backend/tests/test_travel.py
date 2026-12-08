def register_and_login(client, email: str) -> dict:
    registered = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "a-secure-password", "display_name": "Traveler"},
    )
    assert registered.status_code == 201
    logged_in = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "a-secure-password"},
    )
    assert logged_in.status_code == 200
    return logged_in.json()


def auth_headers(tokens: dict) -> dict:
    return {"Authorization": f"Bearer {tokens['access_token']}"}


def test_create_list_retrieve_and_update_trip(client) -> None:
    tokens = register_and_login(client, "trip-owner@example.com")
    created = client.post(
        "/api/v1/trips",
        headers=auth_headers(tokens),
        json={
            "title": "Japan adventure",
            "origin": "Mumbai",
            "start_date": "2027-03-10",
            "end_date": "2027-03-17",
            "flexible_dates": False,
            "budget_amount": "2800.00",
            "budget_currency": "usd",
            "destinations": [{"name": "Tokyo", "country": "Japan", "stay_nights": 7}],
            "travelers": [{"traveler_type": "adult", "age": 30, "name": "Asha"}],
            "budget_breakdowns": [{"category": "lodging", "amount": "1200.00", "currency": "USD"}],
            "travel_preferences": {
                "pace": "balanced",
                "interests": ["culture", "food"],
                "transportation": ["train"],
            },
        },
    )
    assert created.status_code == 201
    trip = created.json()
    assert trip["destinations"][0]["name"] == "Tokyo"
    assert trip["budget_currency"] == "USD"
    assert trip["travel_preferences"]["interests"] == ["culture", "food"]

    listed = client.get("/api/v1/trips", headers=auth_headers(tokens))
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()] == [trip["id"]]

    detail = client.get(f"/api/v1/trips/{trip['id']}", headers=auth_headers(tokens))
    assert detail.status_code == 200

    updated = client.patch(
        f"/api/v1/trips/{trip['id']}",
        headers=auth_headers(tokens),
        json={"title": "Japan cultural trip", "status": "planning"},
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Japan cultural trip"


def test_trip_is_owned_and_soft_deleted(client) -> None:
    first = register_and_login(client, "first-trip@example.com")
    second = register_and_login(client, "second-trip@example.com")
    created = client.post(
        "/api/v1/trips",
        headers=auth_headers(first),
        json={"title": "Private trip", "destinations": [{"name": "Paris"}]},
    )
    assert created.status_code == 201
    trip_id = created.json()["id"]

    denied = client.get(f"/api/v1/trips/{trip_id}", headers=auth_headers(second))
    assert denied.status_code == 404

    deleted = client.delete(f"/api/v1/trips/{trip_id}", headers=auth_headers(first))
    assert deleted.status_code == 204
    missing = client.get(f"/api/v1/trips/{trip_id}", headers=auth_headers(first))
    assert missing.status_code == 404
    assert client.get("/api/v1/trips", headers=auth_headers(first)).json() == []


def test_trip_validation_rejects_reverse_dates(client) -> None:
    tokens = register_and_login(client, "dates@example.com")
    response = client.post(
        "/api/v1/trips",
        headers=auth_headers(tokens),
        json={
            "title": "Invalid dates",
            "start_date": "2027-05-10",
            "end_date": "2027-05-01",
        },
    )
    assert response.status_code == 422


def test_preferences_and_itinerary_versions(client) -> None:
    tokens = register_and_login(client, "itinerary@example.com")
    trip = client.post(
        "/api/v1/trips",
        headers=auth_headers(tokens),
        json={"title": "Rome week", "destinations": [{"name": "Rome"}]},
    )
    assert trip.status_code == 201
    trip_id = trip.json()["id"]

    preferences = client.put(
        f"/api/v1/trips/{trip_id}/preferences",
        headers=auth_headers(tokens),
        json={
            "pace": "relaxed",
            "interests": ["art", "history"],
            "dietary_requirements": ["vegetarian"],
        },
    )
    assert preferences.status_code == 200
    assert preferences.json()["pace"] == "relaxed"

    first = client.post(
        f"/api/v1/trips/{trip_id}/itineraries",
        headers=auth_headers(tokens),
        json={
            "title": "Rome draft",
            "status": "draft",
            "created_by": "agent",
            "activities": [{
                "day_number": 1,
                "sequence": 0,
                "title": "Colosseum area",
                "activity_type": "activity",
                "location_name": "Rome",
            }],
        },
    )
    assert first.status_code == 201
    itinerary = first.json()
    assert itinerary["version_number"] == 1
    assert itinerary["activities"][0]["location_name"] == "Rome"

    edited = client.patch(
        f"/api/v1/itineraries/{itinerary['id']}",
        headers=auth_headers(tokens),
        json={
            "status": "edited",
            "activities": [{
                "day_number": 1,
                "sequence": 1,
                "title": "Museum visit",
                "activity_type": "activity",
                "metadata": {"source": "draft"},
            }],
        },
    )
    assert edited.status_code == 200
    assert edited.json()["status"] == "edited"
    assert edited.json()["activities"][0]["title"] == "Museum visit"

    second = client.post(
        f"/api/v1/trips/{trip_id}/itineraries",
        headers=auth_headers(tokens),
        json={"title": "Rome revised", "status": "generated"},
    )
    assert second.status_code == 201
    assert second.json()["version_number"] == 2
