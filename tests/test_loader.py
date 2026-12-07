import load_appointment_guidance as loader


def test_default_entry_point_never_creates_persistent_resources(monkeypatch, capsys):
    class PreviewClient:
        def __init__(self, api_key):
            assert api_key == "test-key"

        def embed(self, text):
            return [0.2, 0.8]

        def create_collection(self, *args):
            raise AssertionError("Preview must not create a collection")

        def upsert(self, *args):
            raise AssertionError("Preview must not store vectors")

    monkeypatch.setenv("INFRAI_API_KEY", "test-key")
    monkeypatch.setattr("sys.argv", ["load_appointment_guidance.py"])
    monkeypatch.setattr(loader, "InfraiSearchClient", PreviewClient)
    loader.main()
    output = capsys.readouterr().out
    assert "telehealth-setup" in output
    assert "no persistent collection was created" in output


def test_persistence_uses_embedding_field(monkeypatch, capsys):
    stored = []

    class PersistClient:
        def __init__(self, api_key):
            pass

        def embed(self, text):
            return [0.2, 0.8]

        def create_collection(self, collection, dimension):
            assert collection == "test-guidance"
            assert dimension == 2

        def upsert(self, collection, vectors):
            assert collection == "test-guidance"
            stored.extend(vectors)

    monkeypatch.setenv("INFRAI_API_KEY", "test-key")
    monkeypatch.setenv("INFRAI_COLLECTION", "test-guidance")
    monkeypatch.setattr("sys.argv", ["load_appointment_guidance.py", "--persist"])
    monkeypatch.setattr(loader, "InfraiSearchClient", PersistClient)
    loader.main()
    assert len(stored) == len(loader.GUIDANCE)
    for vector, guidance in zip(stored, loader.GUIDANCE):
        assert vector == {
            "id": guidance["id"],
            "embedding": [0.2, 0.8],
            "metadata": guidance["metadata"],
        }
