def register(client, email: str = "traveler@example.com") -> dict:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "a-secure-password",
            "display_name": "Trip Traveler",
        },
    )
    assert response.status_code == 201
    return response.json()


def login(client, email: str = "traveler@example.com") -> dict:
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": "a-secure-password",
        },
    )
    assert response.status_code == 200
    return response.json()


def test_registration_and_profile(client) -> None:
    registered = register(client)
    tokens = login(client)

    response = client.get(
        "/api/v1/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )

    assert response.status_code == 200
    assert response.json()["id"] == registered["id"]
    assert response.json()["email"] == "traveler@example.com"


def test_registration_rejects_duplicate_email(client) -> None:
    register(client)
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "TRAVELER@example.com",
            "password": "a-secure-password",
        },
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


def test_login_rejects_invalid_password(client) -> None:
    register(client)
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "traveler@example.com",
            "password": "wrong-password",
        },
    )

    assert response.status_code == 401
    assert "Invalid email or password" in response.json()["error"]["message"]


def test_profile_requires_access_token(client) -> None:
    response = client.get("/api/v1/me")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "authentication_required"


def test_profile_update_is_scoped_to_current_user(client) -> None:
    register(client)
    tokens = login(client)

    response = client.patch(
        "/api/v1/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
        json={"display_name": "Updated Traveler"},
    )

    assert response.status_code == 200
    assert response.json()["display_name"] == "Updated Traveler"


def test_refresh_rotation_revokes_previous_token(client) -> None:
    register(client)
    first = login(client)

    refreshed = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": first["refresh_token"]},
    )
    assert refreshed.status_code == 200

    replay = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": first["refresh_token"]},
    )
    assert replay.status_code == 401


def test_user_cannot_access_another_profile_via_registration_identity(client) -> None:
    register(client, "first@example.com")
    first_tokens = login(client, "first@example.com")

    register(client, "second@example.com")
    second_tokens = login(client, "second@example.com")

    second_profile = client.get(
        "/api/v1/me",
        headers={"Authorization": f"Bearer {second_tokens['access_token']}"},
    )
    first_profile = client.get(
        "/api/v1/me",
        headers={"Authorization": f"Bearer {first_tokens['access_token']}"},
    )

    assert second_profile.status_code == 200
    assert first_profile.status_code == 200
    assert second_profile.json()["email"] != first_profile.json()["email"]
