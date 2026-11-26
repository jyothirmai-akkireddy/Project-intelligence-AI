import math

import pytest

from app.rag.embeddings import EmbeddingError, SentenceTransformerEmbedder, validate_embeddings


class FakeArray:
    def __init__(self, values):
        self.values = values

    def tolist(self):
        return self.values


class FakeModel:
    def __init__(self, values):
        self.values = values
        self.calls = []

    def encode(self, texts, **kwargs):
        self.calls.append((texts, kwargs))
        return FakeArray(self.values)


def test_embedder_generates_normalized_384_dimension_vectors():
    model = FakeModel([[0.5] * 384, [0.25] * 384])
    embedder = SentenceTransformerEmbedder()
    embedder._model = model
    result = embedder.embed(["risk", "schedule"])
    assert len(result) == 2 and len(result[0]) == 384
    assert model.calls[0][1]["normalize_embeddings"] is True


@pytest.mark.parametrize("vectors,count,message", [
    ([[0.1] * 384], 2, "count"),
    ([[0.1] * 383], 1, "384"),
    ([[math.nan] * 384], 1, "finite"),
])
def test_embedding_validation_rejects_invalid_output(vectors, count, message):
    with pytest.raises(EmbeddingError, match=message):
        validate_embeddings(vectors, count)


def test_empty_embedding_request_does_not_load_model():
    assert SentenceTransformerEmbedder().embed([]) == []
