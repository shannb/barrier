"""Token verification. COACH-mode file: the owner implements verify_token."""
import jwt

from api.identity import Caller
from api.settings import Settings


class AuthError(Exception):
    """Raised for any token that must not be trusted. The API maps it to 401."""


def verify_token(token: str, settings: Settings) -> Caller:
    """Verify a bearer token and return the caller it identifies.

    Must reject (raise AuthError) any token that is expired, issued for a
    different audience or issuer, signed with an algorithm other than the one
    the server pins, unsigned, or whose payload was altered after signing.
    Groups come only from the verified payload.
    """

    try:
        decoded_token = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
            audience=settings.jwt_audience,
            issuer=settings.jwt_issuer,
            options={"require": ["exp", "sub"]},
        )
    except jwt.InvalidTokenError as e:
        raise AuthError("Invalid token") from e
    
    groups = decoded_token.get("groups", None)
    if isinstance(groups, list):
        if not all(isinstance(group, str) for group in groups):
            raise AuthError("Invalid groups claim: must be a list of strings")
        groups_set = frozenset(groups)
    else:
        raise AuthError("Invalid groups claim: must be a list of strings")
    
    sub = decoded_token["sub"]

    return Caller(sub=sub, groups=groups_set)
