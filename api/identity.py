"""The verified identity of a caller. Built only from a verified token."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Caller:
    sub: str
    groups: frozenset[str]
