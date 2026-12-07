from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Protocol


class SearchBackend(Protocol):
    def embed(self, text: str) -> list[float]:
        raise AssertionError("SearchBackend protocol method")

    def query(
        self,
        collection: str,
        embedding: list[float],
        top_k: int,
        metadata_filter: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        raise AssertionError("SearchBackend protocol method")


class Channel(str, Enum):
    authenticated_portal = "authenticated_portal"
    sms = "sms"
    email = "email"


@dataclass(frozen=True)
class SearchHit:
    content_id: str
    title: str
    workflow: str
    score: float


@dataclass(frozen=True)
class SearchOutcome:
    hits: list[SearchHit]
    notification: str
    contains_appointment_detail: bool


class AppointmentSearch:
    def __init__(self, backend: SearchBackend, collection: str) -> None:
        self._backend = backend
        self._collection = collection

    def search(self, query: str, channel: Channel, top_k: int = 5) -> SearchOutcome:
        embedding = self._backend.embed(query)
        result = self._backend.query(self._collection, embedding, top_k)
        hits = [self._to_hit(match) for match in result.get("matches", [])]
        is_private = channel == Channel.authenticated_portal
        if is_private and hits:
            notification = f"Appointment guidance ready: {hits[0].title}"
        else:
            notification = "You have a new care-team update. Sign in to view it."
        return SearchOutcome(
            hits=hits,
            notification=notification,
            contains_appointment_detail=is_private and bool(hits),
        )

    @staticmethod
    def _to_hit(match: dict[str, Any]) -> SearchHit:
        metadata = match.get("metadata") or {}
        return SearchHit(
            content_id=str(match.get("id", "")),
            title=str(metadata.get("title", "Care guidance")),
            workflow=str(metadata.get("workflow", "appointment")),
            score=float(match.get("score", 0.0)),
        )
