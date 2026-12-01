"""End-to-end auth flow: register -> login -> access a protected route."""


def _register(client, email="dev@example.com", password="strongpass1"):
    return client.post(
        "/auth/register", json={"email": email, "password": password}
    )


def test_register_login_and_me(client):
    response = _register(client)
    assert response.status_code == 201
    assert response.json()["email"] == "dev@example.com"

    response = client.post(
        "/auth/login",
        data={"username": "dev@example.com", "password": "strongpass1"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]

    response = client.get(
        "/users/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    assert response.json()["email"] == "dev@example.com"


def test_duplicate_register_conflicts(client):
    assert _register(client).status_code == 201
    assert _register(client).status_code == 409


def test_login_with_wrong_password_is_unauthorized(client):
    _register(client)
    response = client.post(
        "/auth/login", data={"username": "dev@example.com", "password": "wrong"}
    )
    assert response.status_code == 401


def test_login_with_unknown_email_is_unauthorized(client):
    response = client.post(
        "/auth/login", data={"username": "ghost@example.com", "password": "whatever1"}
    )
    assert response.status_code == 401


def test_register_rejects_short_password(client):
    response = _register(client, password="short")
    assert response.status_code == 422


def test_me_without_token_is_unauthorized(client):
    response = client.get("/users/me")
    assert response.status_code == 401


def test_me_with_garbage_token_is_unauthorized(client):
    response = client.get(
        "/users/me", headers={"Authorization": "Bearer not-a-real-token"}
    )
    assert response.status_code == 401


class TestEmailCaseHandling:
    def test_register_stores_lowercase(self, client):
        res = client.post(
            "/auth/register",
            json={"email": "Dev@Example.com", "password": "strongpass1"},
        )
        assert res.status_code == 201
        assert res.json()["email"] == "dev@example.com"

    def test_login_works_with_any_casing(self, client):
        client.post(
            "/auth/register",
            json={"email": "MixedCase@Example.com", "password": "strongpass1"},
        )
        for username in ("MixedCase@Example.com", "mixedcase@example.com"):
            res = client.post(
                "/auth/login",
                data={"username": username, "password": "strongpass1"},
            )
            assert res.status_code == 200, username

    def test_case_flip_cannot_create_duplicate_account(self, client):
        first = client.post(
            "/auth/register",
            json={"email": "Same@Example.com", "password": "strongpass1"},
        )
        second = client.post(
            "/auth/register",
            json={"email": "same@example.com", "password": "strongpass1"},
        )
        assert first.status_code == 201
        assert second.status_code == 409

    def test_token_subject_matches_stored_email(self, client):
        client.post(
            "/auth/register",
            json={"email": "Me@Example.com", "password": "strongpass1"},
        )
        token = client.post(
            "/auth/login",
            data={"username": "ME@example.com", "password": "strongpass1"},
        ).json()["access_token"]
        me = client.get("/users/me", headers={"Authorization": f"Bearer {token}"})
        assert me.status_code == 200
        assert me.json()["email"] == "me@example.com"
