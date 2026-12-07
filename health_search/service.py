from __future__ import annotations

import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .appointment_search import AppointmentSearch, Channel, SearchHit
from .search_client import InfraiError, InfraiSearchClient


class SearchRequest(BaseModel):
    query: str = Field(min_length=3, max_length=300)
    channel: Channel
    top_k: int = Field(default=5, ge=1, le=20)


class SearchResponse(BaseModel):
    hits: list[SearchHit]
    notification: str
    contains_appointment_detail: bool


app = FastAPI(title="Appointment Content Search")


def get_search() -> AppointmentSearch:
    api_key = os.environ.get("INFRAI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=503, detail="INFRAI_API_KEY is required")
    collection = os.environ.get("INFRAI_COLLECTION", "appointment-guidance")
    return AppointmentSearch(InfraiSearchClient(api_key), collection)


@app.post("/search", response_model=SearchResponse)
def search_appointment_content(request: SearchRequest) -> SearchResponse:
    try:
        outcome = get_search().search(request.query, request.channel, request.top_k)
    except InfraiError as exc:
        status_code = exc.status_code if 400 <= exc.status_code < 500 else 502
        raise HTTPException(status_code=status_code, detail=exc.detail) from exc
    return SearchResponse(
        hits=outcome.hits,
        notification=outcome.notification,
        contains_appointment_detail=outcome.contains_appointment_detail,
    )

