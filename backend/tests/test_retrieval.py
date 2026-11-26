from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_semantic_retrieval_service
from app.db.supabase import SupabaseRequestError
from app.main import app
from app.rag.embeddings import EmbeddingError
from app.services.project_repository import ProjectNotFoundError
from app.services.retrieval_repository import RetrievalRepository
from app.services.semantic_retrieval import SemanticRetrievalService

PROJECT_ID = uuid4()
DOCUMENT_ID = uuid4()
CHUNK_ID = uuid4()


def retrieval_record(**changes):
    item = {
        "chunk_id": str(CHUNK_ID), "document_id": str(DOCUMENT_ID),
        "project_id": str(PROJECT_ID), "filename": "risk.txt", "chunk_index": 0,
        "content": "Schedule risk requires an owner.",
        "metadata": {"char_start": 0, "char_end": 32}, "similarity": 0.82,
    }
    item.update(changes)
    return item


class FakeRetrievalService:
    def __init__(self):
        self.error = None
        self.call = None

    def search(self, project_id, query, top_k, min_similarity):
        if self.error:
            raise self.error
        self.call = (project_id, query, top_k, min_similarity)
        return [retrieval_record()]


@pytest.fixture
def service():
    value = FakeRetrievalService()
    app.dependency_overrides[get_semantic_retrieval_service] = lambda: value
    yield value
    app.dependency_overrides.clear()


@pytest.fixture
def client(service):
    return TestClient(app)


def test_semantic_search_returns_ranked_chunk_citation(client, service):
    response = client.post(
        f"/api/v1/projects/{PROJECT_ID}/retrieval/search",
        json={"query": "  schedule risk  ", "top_k": 3, "min_similarity": 0.25},
    )
    assert response.status_code == 200
    assert response.json()["data"][0]["filename"] == "risk.txt"
    assert service.call == (PROJECT_ID, "schedule risk", 3, 0.25)


@pytest.mark.parametrize("payload", [
    {"query": ""}, {"query": "   "}, {"query": "risk", "top_k": 0},
    {"query": "risk", "top_k": 21}, {"query": "risk", "min_similarity": -0.1},
    {"query": "risk", "min_similarity": 1.1},
])
def test_semantic_search_validates_request(client, payload):
    assert client.post(
        f"/api/v1/projects/{PROJECT_ID}/retrieval/search", json=payload
    ).status_code == 422


@pytest.mark.parametrize("error,status", [
    (ProjectNotFoundError(), 404),
    (EmbeddingError("offline"), 503),
    (SupabaseRequestError("offline"), 503),
])
def test_semantic_search_maps_service_errors(client, service, error, status):
    service.error = error
    response = client.post(
        f"/api/v1/projects/{PROJECT_ID}/retrieval/search", json={"query": "risk"}
    )
    assert response.status_code == status


class FakeClient:
    def __init__(self, result):
        self.result = result
        self.call = None

    def request(self, method, path, **kwargs):
        self.call = (method, path, kwargs)
        return self.result


def test_retrieval_repository_calls_project_scoped_rpc():
    client = FakeClient([retrieval_record()])
    vector = [0.1] * 384
    result = RetrievalRepository(client).search(PROJECT_ID, vector, 4, 0.3)
    assert result[0]["chunk_id"] == str(CHUNK_ID)
    payload = client.call[2]["json"]
    assert payload == {
        "query_embedding": vector, "match_project_id": str(PROJECT_ID),
        "match_count": 4, "min_similarity": 0.3,
    }


class FakeProjects:
    def get(self, project_id):
        if project_id != PROJECT_ID:
            raise ProjectNotFoundError()


class FakeEmbedder:
    def __init__(self):
        self.texts = None

    def embed(self, texts):
        self.texts = texts
        return [[0.2] * 384]


class FakeRetrieval:
    def __init__(self):
        self.call = None

    def search(self, project_id, embedding, top_k, min_similarity):
        self.call = (project_id, embedding, top_k, min_similarity)
        return [retrieval_record()]


def test_retrieval_service_checks_project_embeds_and_searches():
    repository, embedder = FakeRetrieval(), FakeEmbedder()
    service = SemanticRetrievalService(repository, FakeProjects(), embedder)
    result = service.search(PROJECT_ID, "  risk owner  ", 2, 0.1)
    assert result == [retrieval_record()]
    assert embedder.texts == ["risk owner"]
    assert repository.call[0] == PROJECT_ID
    assert len(repository.call[1]) == 384


def test_retrieval_service_rejects_unknown_project_before_embedding():
    embedder = FakeEmbedder()
    service = SemanticRetrievalService(FakeRetrieval(), FakeProjects(), embedder)
    with pytest.raises(ProjectNotFoundError):
        service.search(uuid4(), "risk")
    assert embedder.texts is None
