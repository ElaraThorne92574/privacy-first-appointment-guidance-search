from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass
from typing import Any, Callable

import requests
from openai import OpenAI


@dataclass(frozen=True)
class InfraiError(Exception):
    code: str
    detail: dict[str, Any]
    status_code: int

    def __str__(self) -> str:
        return f"{self.code} (HTTP {self.status_code})"


class InfraiSearchClient:
    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.infrai.cc/v1",
        *,
        sleep: Callable[[float], None] = time.sleep,
        max_retries: int = 3,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._session = requests.Session()
        self._session.headers.update({"Authorization": f"Bearer {api_key}"})
        self._openai = OpenAI(
            api_key=api_key,
            base_url="https://api.infrai.cc/v1",
            max_retries=max_retries,
        )
        self._sleep = sleep
        self._max_retries = max_retries

    def embed(self, text: str) -> list[float]:
        result = self._openai.embeddings.create(
            model="text-embedding-3-small",
            input=text,
        )
        return result.data[0].embedding

    def create_collection(self, collection: str, dimension: int) -> dict[str, Any]:
        return self._request(
            method="POST",
            path="/vector/collection/create",
            body={"collection": collection, "dimension": dimension, "metric": "cosine", "metadata": {}},
            idempotency_key=self._stable_key("collection", collection),
        )

    def upsert(self, collection: str, vectors: list[dict[str, Any]]) -> dict[str, Any]:
        vector_ids = ",".join(str(vector["id"]) for vector in vectors)
        return self._request(
            method="POST",
            path="/vector/upsert",
            body={"collection": collection, "vectors": vectors},
            idempotency_key=self._stable_key(collection, vector_ids),
        )

    def query(
        self,
        collection: str,
        embedding: list[float],
        top_k: int,
        metadata_filter: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return self._request(
            method="POST",
            path="/vector/query",
            body={
                "collection": collection,
                "embedding": embedding,
                "top_k": top_k,
                "filter": metadata_filter or {},
                "include_metadata": True,
            },
        )

    def _request(
        self,
        *,
        method: str,
        path: str,
        body: dict[str, Any],
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        headers = {"Idempotency-Key": idempotency_key} if idempotency_key else None
        for attempt in range(self._max_retries + 1):
            response = self._session.request(
                method=method,
                url=f"{self._base_url}{path}",
                json=body,
                headers=headers,
                timeout=15,
            )
            try:
                envelope = response.json()
            except ValueError:
                response.raise_for_status()
                raise RuntimeError("Infrai returned a non-JSON response")

            if response.status_code == 429 and attempt < self._max_retries:
                retry_after = response.headers.get("Retry-After")
                delay = float(retry_after) if retry_after else 0.5 * (2**attempt)
                self._sleep(delay)
                continue

            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(
                    code=str(error.get("code", "INFRAI_REQUEST_REJECTED")),
                    detail=error,
                    status_code=response.status_code,
                )
            response.raise_for_status()
            return envelope.get("data") or {}
        raise RuntimeError("Retry loop ended without a response")

    @staticmethod
    def _stable_key(namespace: str, value: str) -> str:
        digest = hashlib.sha256(f"{namespace}:{value}".encode()).hexdigest()
        return f"health-search-{digest}"

