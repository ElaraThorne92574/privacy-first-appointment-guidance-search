from health_search.appointment_search import AppointmentSearch, Channel


class StubBackend:
    def __init__(self) -> None:
        self.queried_embedding = None

    def embed(self, text: str) -> list[float]:
        assert text == "How do I prepare for my video visit?"
        return [0.2, 0.8]

    def query(self, collection, embedding, top_k, metadata_filter=None):
        assert collection == "appointment-guidance"
        assert top_k == 3
        self.queried_embedding = embedding
        return {
            "matches": [
                {
                    "id": "telehealth-setup",
                    "score": 0.94,
                    "metadata": {"title": "Telehealth preparation", "workflow": "telehealth"},
                }
            ]
        }


def test_sms_hides_appointment_detail_after_semantic_search():
    backend = StubBackend()
    search = AppointmentSearch(backend, "appointment-guidance")

    result = search.search(
        "How do I prepare for my video visit?",
        channel=Channel.sms,
        top_k=3,
    )

    assert backend.queried_embedding == [0.2, 0.8]
    assert result.hits[0].workflow == "telehealth"
    assert result.contains_appointment_detail is False
    assert result.notification == "You have a new care-team update. Sign in to view it."
    assert "Telehealth" not in result.notification

