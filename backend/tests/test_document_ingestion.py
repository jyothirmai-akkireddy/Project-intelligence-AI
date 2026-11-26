from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_document_ingestion_service
from app.main import app
from app.parsers.base import DocumentExtractionError
from app.services.document_ingestion import MAX_FILE_SIZE, DocumentValidationError, validate_upload
from app.services.document_ingestion import DocumentIngestionService
from app.services.document_repository import DocumentNotFoundError, DuplicateDocumentError
from app.services.project_repository import ProjectNotFoundError

PROJECT_ID = uuid4()
DOCUMENT_ID = uuid4()
NOW = datetime.now(timezone.utc).isoformat()


def document_record(**changes):
    item = {
        "id": str(DOCUMENT_ID), "project_id": str(PROJECT_ID), "filename": "notes.txt",
        "file_type": "txt", "file_size": 12, "storage_path": f"{PROJECT_ID}/{DOCUMENT_ID}/notes.txt",
        "content_hash": "a" * 64, "status": "processing", "error_message": None,
        "extraction_metadata": {"line_count": 1}, "extracted_text_length": 12,
        "created_at": NOW, "updated_at": NOW,
    }
    item.update(changes)
    return item


class FakeProjects:
    def get(self, project_id):
        if project_id != PROJECT_ID:
            raise ProjectNotFoundError()
        return {"id": str(project_id)}


class FakeDocuments:
    def __init__(self):
        self.item = document_record()

    def list(self, project_id):
        return [self.item] if project_id == PROJECT_ID else []

    def get(self, project_id, document_id):
        if project_id != PROJECT_ID or document_id != DOCUMENT_ID:
            raise DocumentNotFoundError()
        return self.item


class FakeService:
    def __init__(self):
        self.projects = FakeProjects()
        self.documents = FakeDocuments()
        self.error = None
        self.last_candidate = None

    def ingest(self, project_id, candidate):
        if self.error:
            raise self.error
        self.projects.get(project_id)
        self.last_candidate = candidate
        return document_record(
            filename=candidate.filename, file_type=candidate.file_type,
            file_size=len(candidate.content), content_hash=candidate.content_hash,
            extracted_text_length=len(candidate.content.decode()),
        )


@pytest.fixture
def service():
    value = FakeService()
    app.dependency_overrides[get_document_ingestion_service] = lambda: value
    yield value
    app.dependency_overrides.clear()


@pytest.fixture
def client(service):
    return TestClient(app)


def test_upload_txt(client, service):
    response = client.post(
        f"/api/v1/projects/{PROJECT_ID}/documents",
        files={"file": ("notes.txt", b"Project risk", "text/plain")},
    )
    assert response.status_code == 201
    assert response.json()["data"]["status"] == "processing"
    assert service.last_candidate.filename == "notes.txt"


def test_list_and_get_documents(client):
    listed = client.get(f"/api/v1/projects/{PROJECT_ID}/documents")
    fetched = client.get(f"/api/v1/projects/{PROJECT_ID}/documents/{DOCUMENT_ID}")
    assert listed.status_code == 200 and len(listed.json()["data"]) == 1
    assert fetched.status_code == 200 and fetched.json()["data"]["id"] == str(DOCUMENT_ID)


def test_project_isolation_returns_not_found(client):
    other = uuid4()
    assert client.get(f"/api/v1/projects/{other}/documents").status_code == 404
    assert client.get(f"/api/v1/projects/{other}/documents/{DOCUMENT_ID}").status_code == 404


@pytest.mark.parametrize("name,content_type,content", [
    ("empty.txt", "text/plain", b""),
    ("malware.exe", "application/octet-stream", b"bad"),
    ("fake.pdf", "text/plain", b"not pdf"),
])
def test_upload_validation(client, name, content_type, content):
    response = client.post(
        f"/api/v1/projects/{PROJECT_ID}/documents", files={"file": (name, content, content_type)}
    )
    assert response.status_code == 422


def test_oversized_upload_validation():
    with pytest.raises(DocumentValidationError, match="20 MiB"):
        validate_upload("large.txt", "text/plain", b"x" * (MAX_FILE_SIZE + 1))


def test_filename_is_sanitized():
    candidate = validate_upload("../../notes.txt", "text/plain", b"safe")
    assert candidate.filename == "notes.txt"


def test_duplicate_document(client, service):
    service.error = DuplicateDocumentError(str(DOCUMENT_ID))
    response = client.post(
        f"/api/v1/projects/{PROJECT_ID}/documents",
        files={"file": ("notes.txt", b"same", "text/plain")},
    )
    assert response.status_code == 409


def test_corrupted_document_error(client, service):
    service.error = DocumentExtractionError("The document is corrupted")
    response = client.post(
        f"/api/v1/projects/{PROJECT_ID}/documents",
        files={"file": ("bad.pdf", b"%PDF-bad", "application/pdf")},
    )
    assert response.status_code == 422


class WorkflowDocuments:
    def __init__(self):
        self.created = None
        self.uploaded = None
        self.updates = []
        self.duplicate = None

    def find_duplicate(self, project_id, content_hash):
        return self.duplicate

    def create(self, payload):
        self.created = payload
        return document_record(**payload)

    def upload(self, path, content, content_type):
        self.uploaded = (path, content, content_type)

    def update(self, document_id, payload):
        self.updates.append(payload)
        return document_record(
            id=str(document_id),
            extracted_text_length=len(payload.get("extracted_text", "")),
            **payload,
        )


class WorkflowChunks:
    def __init__(self):
        self.created = None

    def create_many(self, document_id, project_id, chunks, embeddings=None):
        self.created = (document_id, project_id, chunks, embeddings)
        return chunks


class FailingWorkflowChunks:
    def create_many(self, document_id, project_id, chunks, embeddings=None):
        raise RuntimeError("database unavailable")


class WorkflowEmbedder:
    def embed(self, texts):
        return [[0.1] * 384 for _ in texts]


def test_ingestion_workflow_stores_and_extracts():
    documents = WorkflowDocuments()
    chunks = WorkflowChunks()
    workflow = DocumentIngestionService(documents, FakeProjects(), chunks)
    candidate = validate_upload("notes.txt", "text/plain", b"Risk and action")
    result = workflow.ingest(PROJECT_ID, candidate)
    assert documents.created["status"] == "pending"
    assert documents.uploaded[0].startswith(f"{PROJECT_ID}/")
    assert documents.updates[-1]["status"] == "processing"
    assert documents.updates[-1]["extracted_text"] == "Risk and action"
    assert result["extracted_text_length"] == len("Risk and action")
    assert chunks.created[1] == PROJECT_ID
    assert chunks.created[2][0].content == "Risk and action"


def test_ingestion_workflow_marks_corrupt_file_failed():
    documents = WorkflowDocuments()
    workflow = DocumentIngestionService(documents, FakeProjects())
    candidate = validate_upload("bad.pdf", "application/pdf", b"%PDF-broken")
    with pytest.raises(DocumentExtractionError):
        workflow.ingest(PROJECT_ID, candidate)
    assert documents.updates[-1]["status"] == "failed"
    assert "corrupted" in documents.updates[-1]["error_message"]


def test_ingestion_workflow_marks_chunk_persistence_failure_failed():
    documents = WorkflowDocuments()
    workflow = DocumentIngestionService(documents, FakeProjects(), FailingWorkflowChunks())
    candidate = validate_upload("notes.txt", "text/plain", b"Risk and action")
    with pytest.raises(RuntimeError, match="database unavailable"):
        workflow.ingest(PROJECT_ID, candidate)
    assert documents.updates[-1] == {
        "status": "failed", "error_message": "Document processing failed"
    }


def test_ingestion_workflow_embeds_chunks_and_marks_document_indexed():
    documents = WorkflowDocuments()
    chunks = WorkflowChunks()
    workflow = DocumentIngestionService(
        documents, FakeProjects(), chunks, embedder=WorkflowEmbedder()
    )
    result = workflow.ingest(
        PROJECT_ID, validate_upload("notes.txt", "text/plain", b"Risk and action")
    )
    assert len(chunks.created[3][0]) == 384
    assert documents.updates[-1] == {"status": "indexed", "error_message": None}
    assert result["status"] == "indexed"


def test_ingestion_workflow_rejects_duplicate_before_create():
    documents = WorkflowDocuments()
    documents.duplicate = document_record()
    workflow = DocumentIngestionService(documents, FakeProjects())
    with pytest.raises(DuplicateDocumentError):
        workflow.ingest(PROJECT_ID, validate_upload("notes.txt", "text/plain", b"same"))
    assert documents.created is None
