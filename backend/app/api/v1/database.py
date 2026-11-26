from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import get_project_repository
from app.db.supabase import SupabaseRequestError
from app.schemas.project import DatabaseHealthEnvelope
from app.services.project_repository import ProjectRepository

router = APIRouter(prefix="/database", tags=["Database"])


@router.get("/health", response_model=DatabaseHealthEnvelope)
def database_health(repo: ProjectRepository = Depends(get_project_repository)):
    try:
        repo.health()
        bucket = repo.storage_bucket()
    except SupabaseRequestError as exc:
        raise HTTPException(status_code=503, detail="Database or storage is unavailable") from exc
    if bucket.get("public") is not False:
        raise HTTPException(status_code=503, detail="Storage bucket must be private")
    return {"data": {
        "status": "healthy", "database": "connected", "storage": "private",
        "bucket": repo.client.settings.storage_bucket,
    }}
