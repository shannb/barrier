"""Runtime settings read from the environment (and .env in development)."""
import os
from dataclasses import dataclass
from functools import lru_cache

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    jwt_secret: str
    jwt_issuer: str
    jwt_audience: str
    jwt_algorithm: str
    jwt_ttl_seconds: int


@lru_cache
def get_settings() -> Settings:
    load_dotenv()
    return Settings(
        jwt_secret=os.environ["BARRIER_JWT_SECRET"],
        jwt_issuer=os.environ.get("BARRIER_JWT_ISSUER", "barrier-dev"),
        jwt_audience=os.environ.get("BARRIER_JWT_AUDIENCE", "barrier-api"),
        jwt_algorithm="HS256",
        jwt_ttl_seconds=int(os.environ.get("BARRIER_JWT_TTL_SECONDS", "3600")),
    )
