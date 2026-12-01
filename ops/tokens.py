"""Issue development tokens for the seven test users.

Usage: uv run python -m ops.tokens [user]
"""
import sys
import time

import jwt

from api.settings import Settings, get_settings

USERS: dict[str, list[str]] = {
    "public": ["public"],
    "research": ["research"],
    "atlas": ["deal-atlas"],
    "borealis": ["deal-borealis"],
    "compliance": ["compliance"],
    "dual": ["research", "deal-atlas"],
    "bare": ["public"],
}


def issue_token(sub: str, groups: list[str], settings: Settings, ttl_seconds: int | None = None) -> str:
    """Return a correctly signed token. Tests can build bad tokens from this shape."""
    now = int(time.time())
    payload = {
        "sub": sub,
        "groups": groups,
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "iat": now,
        "exp": now + (ttl_seconds if ttl_seconds is not None else settings.jwt_ttl_seconds),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def token_for(user: str, settings: Settings) -> str:
    return issue_token(user, USERS[user], settings)


def main(argv: list[str]) -> None:
    settings = get_settings()
    names = argv or list(USERS)
    for name in names:
        print(f"{name}\t{token_for(name, settings)}")


if __name__ == "__main__":
    main(sys.argv[1:])
