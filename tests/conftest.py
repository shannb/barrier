"""Shared fixtures. Tests run offline with a fixed dev secret."""
import os
from collections.abc import Callable, Iterator

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("BARRIER_JWT_SECRET", "test-secret-not-for-production-0123456789")

from api.app import create_app  # noqa: E402
from api.settings import Settings, get_settings  # noqa: E402
from ops.tokens import USERS, token_for  # noqa: E402


@pytest.fixture
def settings() -> Settings:
    return get_settings()


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(create_app()) as c:
        yield c


@pytest.fixture
def token(settings: Settings) -> Callable[[str], str]:
    """token("dual") -> a valid bearer token for that test user."""
    return lambda user: token_for(user, settings)


@pytest.fixture
def users() -> dict[str, list[str]]:
    return USERS
