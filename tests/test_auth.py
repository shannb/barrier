import base64
import json
import time
from typing import Any

import jwt
import pytest
from fastapi.testclient import TestClient

from api.auth import AuthError, verify_token
from api.settings import Settings, get_settings
from ops.tokens import USERS


def make_payload(settings: Settings, **overrides: Any) -> dict[str, Any]:
    """A fully valid payload; each bad-token test overrides exactly one claim."""
    now = int(time.time())
    payload: dict[str, Any] = {
        "sub": "public",
        "groups": USERS["public"],
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "iat": now,
        "exp": now + settings.jwt_ttl_seconds,
    }
    payload.update(overrides)
    return payload


def sign(payload: dict[str, Any], settings: Settings) -> str:
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def b64url_decode(part: str) -> bytes:
    return base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))


# --- verify_token: bad tokens -------------------------------------------------


def test_token_with_wrong_algorithm_raises_auth_error() -> None:
    """Validly signed with HS512 and the right secret: only the pinned alg rejects it."""
    settings = get_settings()
    token = jwt.encode(make_payload(settings), settings.jwt_secret, algorithm="HS512")
    with pytest.raises(AuthError):
        verify_token(token, settings)


def test_token_with_unsigned_token_raises_auth_error() -> None:
    """alg: none, empty signature."""
    settings = get_settings()
    unsigned_token = jwt.encode(make_payload(settings), key=None, algorithm="none")
    assert unsigned_token.endswith(".")

    with pytest.raises(AuthError):
        verify_token(unsigned_token, settings)


def test_token_with_wrong_audience_raises_auth_error() -> None:
    settings = get_settings()
    token = sign(make_payload(settings, aud="not-barrier-api"), settings)

    with pytest.raises(AuthError):
        verify_token(token, settings)


def test_token_with_wrong_issuer_raises_auth_error() -> None:
    settings = get_settings()
    token = sign(make_payload(settings, iss="not-barrier-dev"), settings)

    with pytest.raises(AuthError):
        verify_token(token, settings)


def test_token_with_expired_timestamp_raises_auth_error() -> None:
    settings = get_settings()
    now = int(time.time())
    token = sign(make_payload(settings, iat=now - 7200, exp=now - 3600), settings)

    with pytest.raises(AuthError):
        verify_token(token, settings)


def test_token_with_altered_payload_raises_auth_error() -> None:
    """Swap in an escalated payload but keep the original header and signature."""
    settings = get_settings()
    header, payload_part, signature = sign(make_payload(settings), settings).split(".")

    claims = json.loads(b64url_decode(payload_part))
    claims["groups"] = ["compliance"]
    altered_token = ".".join([header, b64url(json.dumps(claims).encode()), signature])

    # Guard: the tampered token is well-formed and really carries the new groups,
    # so a rejection can only come from the signature check.
    unverified = jwt.decode(altered_token, options={"verify_signature": False})
    assert unverified["groups"] == ["compliance"]

    with pytest.raises(AuthError):
        verify_token(altered_token, settings)


def test_token_with_missing_signature_raises_auth_error() -> None:
    settings = get_settings()
    header, payload_part, _ = sign(make_payload(settings), settings).split(".")

    with pytest.raises(AuthError):
        verify_token(f"{header}.{payload_part}", settings)


def test_token_with_invalid_signature_raises_auth_error() -> None:
    settings = get_settings()
    header, payload_part, _ = sign(make_payload(settings), settings).split(".")

    with pytest.raises(AuthError):
        verify_token(f"{header}.{payload_part}.invalidsignature", settings)


def test_empty_token_raises_auth_error() -> None:
    with pytest.raises(AuthError):
        verify_token("", get_settings())


def test_token_with_missing_exp_claim_raises_auth_error() -> None:
    settings = get_settings()
    payload = make_payload(settings)
    del payload["exp"]
    token = sign(payload, settings)

    with pytest.raises(AuthError):
        verify_token(token, settings)


# --- verify_token: good token -------------------------------------------------


def test_valid_token_with_multiple_groups_returns_caller() -> None:
    settings = get_settings()
    token = sign(make_payload(settings, sub="dual", groups=USERS["dual"]), settings)

    caller = verify_token(token, settings)

    assert caller.sub == "dual"
    assert caller.groups == frozenset(USERS["dual"])

def test_valid_token_missing_groups_claim_raises_auth_error() -> None:
    settings = get_settings()
    payload = make_payload(settings, sub="nogroups")
    del payload["groups"]
    token = sign(payload, settings)

    with pytest.raises(AuthError):
        verify_token(token, settings)

def test_valid_token_with_no_groups_returns_caller() -> None:
    settings = get_settings()
    payload = make_payload(settings, sub="nogroups", groups=[])
    token = sign(payload, settings)

    caller = verify_token(token, settings)

    assert caller.sub == "nogroups"
    assert caller.groups == frozenset()

@pytest.mark.parametrize("invalid_groups", [[{}], [1], ["research", 1]])
def test_valid_token_with_groups_as_non_string_raises_auth_error(invalid_groups) -> None:
    settings = get_settings()
    payload = make_payload(settings, sub="invalidgroups", groups=invalid_groups)
    token = sign(payload, settings)

    with pytest.raises(AuthError):
        verify_token(token, settings)

@pytest.mark.parametrize("invalid_groups", ["notalist", {"compliance": True}, 5, None])
def test_valid_token_with_groups_as_non_list_raises_auth_error(invalid_groups) -> None:
    settings = get_settings()
    payload = make_payload(settings, sub="invalidgroups", groups=invalid_groups)
    token = sign(payload, settings)

    with pytest.raises(AuthError):
        verify_token(token, settings)


# --- /whoami endpoint ---------------------------------------------------------


@pytest.mark.parametrize("user", list(USERS))
def test_whoami_returns_correct_groups_for_every_user(client: TestClient, token: Any, user: str) -> None:
    resp = client.get("/whoami", headers={"Authorization": f"Bearer {token(user)}"})

    assert resp.status_code == 200
    assert resp.json() == {"sub": user, "groups": sorted(USERS[user])}


def test_whoami_without_token_returns_401(client: TestClient) -> None:
    resp = client.get("/whoami")

    assert resp.status_code == 401


def test_whoami_ignores_groups_in_body_without_token(client: TestClient) -> None:
    resp = client.request("GET", "/whoami", json={"sub": "x", "groups": ["compliance"]})

    assert resp.status_code == 401


def test_whoami_ignores_groups_in_body_with_valid_token(client: TestClient, token: Any) -> None:
    """A real token plus body groups: the body must not add privileges."""
    resp = client.request(
        "GET",
        "/whoami",
        headers={"Authorization": f"Bearer {token('bare')}"},
        json={"groups": ["compliance"]},
    )

    assert resp.status_code == 200
    assert resp.json()["groups"] == ["public"]
