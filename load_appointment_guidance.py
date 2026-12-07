from __future__ import annotations

import argparse
import math
import os

from health_search.search_client import InfraiSearchClient


GUIDANCE = [
    {
        "id": "arrival-window",
        "text": "Patients should arrive 15 minutes before an in-person appointment for check-in.",
        "metadata": {"title": "Arrival and check-in", "workflow": "arrival"},
    },
    {
        "id": "reschedule-path",
        "text": "To reschedule, use the patient portal or call the care team before the appointment window.",
        "metadata": {"title": "Rescheduling an appointment", "workflow": "reschedule"},
    },
    {
        "id": "telehealth-setup",
        "text": "For telehealth, test camera access and join from a private location ten minutes early.",
        "metadata": {"title": "Telehealth preparation", "workflow": "telehealth"},
    },
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Preview appointment guidance search in memory.")
    parser.add_argument(
        "--persist", action="store_true",
        help="Create and fill a persistent collection; clean up with DELETE /v1/vector/collection/delete.",
    )
    args = parser.parse_args()
    api_key = os.environ["INFRAI_API_KEY"]
    collection = os.environ.get("INFRAI_COLLECTION", "appointment-guidance")
    client = InfraiSearchClient(api_key)
    first_embedding = client.embed(GUIDANCE[0]["text"])
    if args.persist:
        client.create_collection(collection, len(first_embedding))
    vectors = []
    for index, item in enumerate(GUIDANCE):
        embedding = first_embedding if index == 0 else client.embed(item["text"])
        vectors.append({"id": item["id"], "embedding": embedding, "metadata": item["metadata"]})
    if args.persist:
        client.upsert(collection, vectors)
        print(f"Indexed {len(vectors)} appointment guidance records into {collection}.")
    else:
        query = client.embed("How do I prepare for my video visit?")
        def cosine(vector):
            denominator = math.sqrt(sum(x * x for x in query) * sum(x * x for x in vector["embedding"]))
            return sum(a * b for a, b in zip(query, vector["embedding"])) / denominator if denominator else 0.0
        for vector in sorted(vectors, key=cosine, reverse=True):
            print(f"{vector['id']}: {cosine(vector):.4f} {vector['metadata']['title']}")
        print("In-memory preview complete; no persistent collection was created.")


if __name__ == "__main__":
    main()

