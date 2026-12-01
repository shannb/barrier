"""FastAPI dependencies: turn the Authorization header into a Caller."""
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from api.auth import AuthError, verify_token
from api.identity import Caller
from api.settings import Settings, get_settings

_bearer = HTTPBearer(auto_error=False)


def get_caller(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> Caller:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="invalid or missing token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if creds is None:
        raise unauthorized
    try:
        return verify_token(creds.credentials, settings)
    except AuthError as exc:
        raise unauthorized from exc
