"""Shared pytest fixtures for backend unit/integration tests."""

import os
import sys

import pytest
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token

# Ensure the backend package is importable when running from repo root.
BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)


@pytest.fixture(scope="function", autouse=True)
def _env_defaults(monkeypatch):
    """Provide safe defaults so config lookups never explode under test."""
    monkeypatch.setenv("SECRET_KEY", "test-secret-key")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret")
    monkeypatch.setenv("MYSQL_HOST", "localhost")
    monkeypatch.setenv("MYSQL_USER", "user")
    monkeypatch.setenv("MYSQL_PASSWORD", "pass")
    monkeypatch.setenv("MYSQL_DB", "test_db")


@pytest.fixture
def flask_app():
    """Lightweight Flask app with JWT configured for service-level tests."""
    app = Flask(__name__)
    app.config.update(SECRET_KEY="test-secret-key", JWT_SECRET_KEY="test-jwt-secret", TESTING=True)
    JWTManager(app)
    with app.app_context():
        yield app


@pytest.fixture
def api_app():
    """Full application factory with blueprints registered."""
    from app import create_app

    app = create_app()
    app.config["TESTING"] = True
    with app.app_context():
        yield app


@pytest.fixture
def client(api_app):
    """Flask test client."""
    return api_app.test_client()


@pytest.fixture
def auth_header(api_app):
    """Helper to build Authorization headers with optional manager claim."""

    def _make(is_manager=False, identity="1"):
        with api_app.app_context():
            token = create_access_token(identity=identity, additional_claims={"is_manager": is_manager})
        return {"Authorization": f"Bearer {token}"}

    return _make
