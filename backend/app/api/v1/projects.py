from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_project_repository
from app.db.supabase import SupabaseRequestError
from app.schemas.project import ProjectCreate, ProjectEnvelope, ProjectListEnvelope, ProjectResponse, ProjectUpdate
from app.services.project_repository import ProjectNotFoundError, ProjectRepository

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.post("", response_model=ProjectEnvelope, status_code=status.HTTP_201_CREATED)
def create_project(payload: ProjectCreate, repo: ProjectRepository = Depends(get_project_repository)):
    try:
        return {"data": ProjectResponse.model_validate(repo.create(payload))}
    except SupabaseRequestError as exc:
        raise HTTPException(status_code=503, detail="Database service is unavailable") from exc


@router.get("", response_model=ProjectListEnvelope)
def list_projects(repo: ProjectRepository = Depends(get_project_repository)):
    try:
        return {"data": [ProjectResponse.model_validate(item) for item in repo.list()]}
    except SupabaseRequestError as exc:
        raise HTTPException(status_code=503, detail="Database service is unavailable") from exc


@router.get("/{project_id}", response_model=ProjectEnvelope)
def get_project(project_id: UUID, repo: ProjectRepository = Depends(get_project_repository)):
    try:
        return {"data": ProjectResponse.model_validate(repo.get(project_id))}
    except ProjectNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Project not found") from exc
    except SupabaseRequestError as exc:
        raise HTTPException(status_code=503, detail="Database service is unavailable") from exc


@router.put("/{project_id}", response_model=ProjectEnvelope)
def update_project(project_id: UUID, payload: ProjectUpdate, repo: ProjectRepository = Depends(get_project_repository)):
    try:
        return {"data": ProjectResponse.model_validate(repo.update(project_id, payload))}
    except ProjectNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Project not found") from exc
    except SupabaseRequestError as exc:
        raise HTTPException(status_code=503, detail="Database service is unavailable") from exc
