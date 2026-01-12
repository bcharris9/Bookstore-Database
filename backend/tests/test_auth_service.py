import pytest

from services import auth_service


def test_register_blocks_duplicate_username(flask_app, monkeypatch):
    """Registration should surface duplicate username errors from the DB."""

    class FakeUserModel:
        @staticmethod
        def create(username, email, pw_hash, is_manager):
            raise auth_service.IntegrityError("(1062, 'Duplicate entry' for key 'username')")

    monkeypatch.setattr(auth_service, "UserModel", FakeUserModel)

    with flask_app.app_context():
        resp, status = auth_service.register_user(
            {"username": "alice", "email": "alice@test", "password": "pw"}
        )

    assert status == 409
    assert resp.get_json()["error"] == "Username already exists"


def test_login_fails_on_bad_password(flask_app, monkeypatch):
    """Invalid password returns 401 without exposing details."""

    class FakeUserModel:
        @staticmethod
        def get_by_username(username):
            return {
                "user_id": 9,
                "username": "bob",
                "email": "bob@test",
                "password_hash": "stored-hash",
                "is_manager": 0,
            }

    monkeypatch.setattr(auth_service, "UserModel", FakeUserModel)
    monkeypatch.setattr(auth_service, "verify_password", lambda pw, _: False)

    with flask_app.app_context():
        resp, status = auth_service.login_user({"username": "bob", "password": "wrong"})

    assert status == 401
    assert resp.get_json()["error"] == "Invalid password"


def test_login_success_returns_token_and_user(flask_app, monkeypatch):
    """Happy path login issues a token and returns user details."""

    class FakeUserModel:
        @staticmethod
        def get_by_username(username):
            return {
                "user_id": 5,
                "username": "charlie",
                "email": "c@test",
                "password_hash": "stored-hash",
                "is_manager": 1,
            }

    monkeypatch.setattr(auth_service, "UserModel", FakeUserModel)
    monkeypatch.setattr(auth_service, "verify_password", lambda pw, _: True)
    monkeypatch.setattr(auth_service, "create_access_token", lambda **_: "fake-token")

    with flask_app.app_context():
        resp, status = auth_service.login_user({"username": "charlie", "password": "ok"})

    payload = resp.get_json()

    assert status == 200
    assert payload["message"] == "Login successful"
    assert payload["access_token"] == "fake-token"
    assert payload["user"]["user_id"] == 5
    assert payload["user"]["is_manager"] is True
