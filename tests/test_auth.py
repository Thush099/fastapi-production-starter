"""End-to-end auth flow: register -> login -> access a protected route."""

import jwt

from app.config import settings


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


def test_concurrent_duplicate_register_conflicts(client, monkeypatch):
    """Two requests can both pass the pre-check before either commits."""
    from sqlalchemy.orm import Query

    assert _register(client).status_code == 201
    # Simulate the race: the duplicate pre-check sees no existing row.
    monkeypatch.setattr(Query, "first", lambda self: None)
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


def test_validation_error_does_not_echo_password(client):
    password = "z" * 4
    response = _register(client, password=password)
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "password"]
    assert set(response.json()["detail"][0]) == {"loc", "msg", "type"}
    assert password not in response.text


def test_lone_surrogate_password_returns_422_not_500(client):
    response = client.post(
        "/auth/register",
        content=r'{"email":"surrogate@example.com","password":"abcdefgh\ud800"}',
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422


def test_me_without_token_is_unauthorized(client):
    response = client.get("/users/me")
    assert response.status_code == 401


def test_me_with_garbage_token_is_unauthorized(client):
    response = client.get(
        "/users/me", headers={"Authorization": "Bearer not-a-real-token"}
    )
    assert response.status_code == 401


def test_token_without_expiry_is_unauthorized(client):
    _register(client)
    token = jwt.encode(
        {"sub": "dev@example.com"},
        settings.secret_key,
        algorithm=settings.algorithm,
    )
    response = client.get(
        "/users/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 401


def test_token_with_malformed_expiry_is_unauthorized(client):
    _register(client)
    for exp in (None, [], {}):
        token = jwt.encode(
            {"sub": "dev@example.com", "exp": exp},
            settings.secret_key,
            algorithm=settings.algorithm,
        )
        response = client.get(
            "/users/me", headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 401, (exp, response.text)


def test_token_with_string_expiry_is_unauthorized(client):
    """PyJWT accepts numeric strings, but JWT NumericDate must be a number."""
    _register(client)
    token = jwt.encode(
        {"sub": "dev@example.com", "exp": "9999999999"},
        settings.secret_key,
        algorithm=settings.algorithm,
    )
    response = client.get(
        "/users/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 401, response.text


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

    def test_login_with_punycode_form_after_unicode_registration(self, client):
        client.post(
            "/auth/register",
            json={"email": "Person@Bücher.de", "password": "strongpass1"},
        )
        res = client.post(
            "/auth/login",
            data={"username": "person@xn--bcher-kva.de", "password": "strongpass1"},
        )
        assert res.status_code == 200

    def test_login_with_unicode_form_after_punycode_registration(self, client):
        client.post(
            "/auth/register",
            json={"email": "person@xn--bcher-kva.de", "password": "strongpass1"},
        )
        res = client.post(
            "/auth/login",
            data={"username": "Person@Bücher.de", "password": "strongpass1"},
        )
        assert res.status_code == 200

    def test_malformed_login_email_is_unauthorized(self, client):
        res = client.post(
            "/auth/login", data={"username": "not-an-email", "password": "strongpass1"}
        )
        assert res.status_code == 401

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


class TestPasswordLength:
    """bcrypt only uses the first 72 bytes; longer passwords must not slip in."""

    def test_password_of_exactly_72_bytes_works(self, client):
        password = "a" * 72
        assert _register(client, password=password).status_code == 201
        response = client.post(
            "/auth/login",
            data={"username": "dev@example.com", "password": password},
        )
        assert response.status_code == 200

    def test_register_rejects_73_byte_password(self, client):
        assert _register(client, password="a" * 73).status_code == 422

    def test_register_counts_utf8_bytes_not_characters(self, client):
        # 37 characters, but 74 UTF-8 bytes.
        assert _register(client, password="é" * 37).status_code == 422

    def test_password_tail_is_not_ignored(self, client):
        password = "a" * 72
        assert _register(client, password=password).status_code == 201
        response = client.post(
            "/auth/login",
            data={"username": "dev@example.com", "password": password + "tail"},
        )
        assert response.status_code == 401

    def test_verify_password_rejects_over_72_bytes(self):
        from app.security import hash_password, verify_password

        hashed = hash_password("a" * 72)
        assert verify_password("a" * 72 + "tail", hashed) is False
