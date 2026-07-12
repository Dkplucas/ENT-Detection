"""
Pytest configuration and shared fixtures.
"""

import os
import pytest
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient
from sqlmodel import SQLModel, create_engine, Session
from sqlmodel.pool import StaticPool

from app.main import app
from app.database import get_session
from app.config import settings


@pytest.fixture
def temp_db():
    """Create temporary in-memory SQLite database for testing."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture
def client(temp_db):
    """Create test client with temporary database."""
    def get_session_override():
        return temp_db

    app.dependency_overrides[get_session] = get_session_override

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def api_key():
    """Valid test API key."""
    return "test-key-" + "a" * 28  # 32 chars total


@pytest.fixture
def mock_sendgrid():
    """Mock SendGrid client."""
    with patch('app.services.SendGridAPIClient') as mock:
        yield mock


@pytest.fixture
def mock_pubmed():
    """Mock PubMed client."""
    with patch('app.evidence_retriever.PubMedClient') as mock:
        yield mock


@pytest.fixture
def env_vars():
    """Temporarily set environment variables for testing."""
    original_env = os.environ.copy()

    def _set_env(**kwargs):
        os.environ.update(kwargs)
        return kwargs

    yield _set_env

    # Restore original environment
    os.environ.clear()
    os.environ.update(original_env)


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    """Reset rate limiter state between tests."""
    from app.rate_limiter import _rate_limiter

    _rate_limiter.buckets.clear()

    yield

    _rate_limiter.buckets.clear()


@pytest.fixture(autouse=True)
def reset_request_context():
    """Reset request context between tests."""
    from app.security import RequestContext

    # Clear any existing context
    RequestContext._contexts.clear()

    yield

    RequestContext._contexts.clear()


# Disable rate limiting in tests by default
@pytest.fixture
def no_rate_limit(monkeypatch):
    """Disable rate limiting for tests."""
    from app.rate_limiter import RateLimitMiddleware

    async def mock_call(self, request, call_next):
        return await call_next(request)

    monkeypatch.setattr(RateLimitMiddleware, '__call__', mock_call)
