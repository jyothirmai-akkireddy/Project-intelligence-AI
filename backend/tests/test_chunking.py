from uuid import uuid4

import pytest

from app.rag.chunking import TextChunker
from app.services.chunk_repository import ChunkRepository


def test_short_text_is_one_chunk_with_source_metadata():
    chunks = TextChunker().split("  Project risk and mitigation.  ", {"page_count": 1})
    assert [chunk.content for chunk in chunks] == ["Project risk and mitigation."]
    assert chunks[0].metadata == {
        "page_count": 1, "char_start": 2, "char_end": 30, "chunk_size": 28,
    }


def test_long_text_is_bounded_ordered_and_overlapping():
    text = " ".join(f"risk-{index:03d}" for index in range(250))
    chunks = TextChunker(chunk_size=120, overlap=25).split(text)
    assert len(chunks) > 1
    assert [chunk.index for chunk in chunks] == list(range(len(chunks)))
    assert all(0 < len(chunk.content) <= 120 for chunk in chunks)
    assert all(
        current.metadata["char_start"] < previous.metadata["char_end"]
        for previous, current in zip(chunks, chunks[1:])
    )
    assert all(text[c.metadata["char_start"]:c.metadata["char_end"]] == c.content for c in chunks)


@pytest.mark.parametrize("size,overlap", [(0, 0), (10, -1), (10, 10), (10, 11)])
def test_invalid_configuration(size, overlap):
    with pytest.raises(ValueError):
        TextChunker(size, overlap)


class FakeClient:
    def __init__(self):
        self.json = None

    def request(self, method, path, **kwargs):
        self.json = kwargs["json"]
        return [{"id": str(uuid4()), **item} for item in self.json]


def test_chunk_repository_writes_project_scoped_rows_without_embeddings():
    client = FakeClient()
    chunks = TextChunker(20, 5).split("A project risk needs an owner and a due date.")
    document_id, project_id = uuid4(), uuid4()
    result = ChunkRepository(client).create_many(document_id, project_id, chunks)
    assert len(result) == len(chunks)
    assert all(row["document_id"] == str(document_id) for row in client.json)
    assert all(row["project_id"] == str(project_id) for row in client.json)
    assert all("embedding" not in row for row in client.json)


def test_chunk_repository_writes_embeddings_with_matching_chunks():
    client = FakeClient()
    chunks = TextChunker(20, 5).split("A project risk needs an owner and a due date.")
    embeddings = [[0.25] * 384 for _ in chunks]
    ChunkRepository(client).create_many(uuid4(), uuid4(), chunks, embeddings)
    assert [row["embedding"] for row in client.json] == embeddings


def test_chunk_repository_rejects_mismatched_embedding_count():
    chunks = TextChunker().split("Project risk")
    with pytest.raises(ValueError, match="count"):
        ChunkRepository(FakeClient()).create_many(uuid4(), uuid4(), chunks, [])
