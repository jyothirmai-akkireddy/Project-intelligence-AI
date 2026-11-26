from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_project_repository
from app.db.supabase import SupabaseRequestError
from app.main import app
from app.services.project_repository import ProjectNotFoundError

NOW = datetime.now(timezone.utc).isoformat()
PROJECT_ID = uuid4()


def record(**changes):
    value = {"id": str(PROJECT_ID), "name": "Alpha", "description": "Plan", "created_at": NOW, "updated_at": NOW}
    value.update(changes)
    return value


class FakeRepository:
    def __init__(self):
        self.client = SimpleNamespace(settings=SimpleNamespace(storage_bucket="project-documents"))
        self.item = record()
        self.bucket = {"public": False}
        self.error = None

    def _check(self):
        if self.error:
            raise self.error

    def create(self, payload):
        self._check()
        self.item = record(name=payload.name, description=payload.description)
        return self.item

    def list(self):
        self._check()
        return [self.item]

    def get(self, project_id):
        self._check()
        if project_id != PROJECT_ID:
            raise ProjectNotFoundError()
        return self.item

    def update(self, project_id, payload):
        self.get(project_id)
        self.item.update(payload.model_dump(exclude_none=True))
        return self.item

    def health(self):
        self._check()

    def storage_bucket(self):
        self._check()
        return self.bucket


@pytest.fixture
def fake_repo():
    repo = FakeRepository()
    app.dependency_overrides[get_project_repository] = lambda: repo
    yield repo
    app.dependency_overrides.clear()


@pytest.fixture
def client(fake_repo):
    return TestClient(app)


def test_create_project(client):
    response = client.post("/api/v1/projects", json={"name": "New", "description": "Work"})
    assert response.status_code == 201
    assert response.json()["data"]["name"] == "New"


def test_list_projects(client):
    response = client.get("/api/v1/projects")
    assert response.status_code == 200
    assert len(response.json()["data"]) == 1


def test_get_project(client):
    response = client.get(f"/api/v1/projects/{PROJECT_ID}")
    assert response.status_code == 200
    assert response.json()["data"]["id"] == str(PROJECT_ID)


def test_update_project(client):
    response = client.put(f"/api/v1/projects/{PROJECT_ID}", json={"name": "Updated"})
    assert response.status_code == 200
    assert response.json()["data"]["name"] == "Updated"


@pytest.mark.parametrize("payload", [{"name": ""}, {"name": "x" * 201}, {"description": "x" * 5001}])
def test_invalid_project_data(client, payload):
    assert client.post("/api/v1/projects", json=payload).status_code == 422


def test_invalid_project_identifier(client):
    assert client.get("/api/v1/projects/not-a-uuid").status_code == 422


def test_missing_project(client):
    assert client.get(f"/api/v1/projects/{uuid4()}").status_code == 404


def test_database_failure(client, fake_repo):
    fake_repo.error = SupabaseRequestError("offline")
    assert client.get("/api/v1/projects").status_code == 503


def test_database_health(client):
    response = client.get("/api/v1/database/health")
    assert response.status_code == 200
    assert response.json()["data"]["storage"] == "private"


def test_public_storage_rejected(client, fake_repo):
    fake_repo.bucket = {"public": True}
    assert client.get("/api/v1/database/health").status_code == 503


def test_storage_failure(client, fake_repo):
    fake_repo.error = SupabaseRequestError("offline")
    assert client.get("/api/v1/database/health").status_code == 503


def test_missing_supabase_configuration(monkeypatch):
    app.dependency_overrides.clear()
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)
    response = TestClient(app).get("/api/v1/database/health")
    assert response.status_code == 503
    assert response.json()["detail"] == "Database is not configured"
