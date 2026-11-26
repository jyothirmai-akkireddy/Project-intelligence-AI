from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.api.dependencies import get_document_ingestion_service
from app.db.supabase import SupabaseRequestError
from app.parsers.base import DocumentExtractionError
from app.schemas.document import DocumentEnvelope, DocumentListEnvelope, DocumentResponse
from app.services.document_ingestion import MAX_FILE_SIZE, DocumentIngestionService, DocumentValidationError, validate_upload
from app.services.document_repository import DocumentNotFoundError, DuplicateDocumentError
from app.services.project_repository import ProjectNotFoundError

router = APIRouter(prefix="/projects/{project_id}/documents", tags=["Documents"])


@router.post("", response_model=DocumentEnvelope, status_code=status.HTTP_201_CREATED)
async def upload_document(
    project_id: UUID, file: UploadFile = File(...),
    service: DocumentIngestionService = Depends(get_document_ingestion_service),
):
    content = await file.read(MAX_FILE_SIZE + 1)
    try:
        candidate = validate_upload(file.filename, file.content_type, content)
        result = service.ingest(project_id, candidate)
        return {"data": DocumentResponse.model_validate(result)}
    except DocumentValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except DuplicateDocumentError as exc:
        raise HTTPException(status_code=409, detail=f"Duplicate document: {exc}") from exc
    except ProjectNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Project not found") from exc
    except DocumentExtractionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except SupabaseRequestError as exc:
        raise HTTPException(status_code=503, detail="Database or storage service is unavailable") from exc


@router.get("", response_model=DocumentListEnvelope)
def list_documents(project_id: UUID, service: DocumentIngestionService = Depends(get_document_ingestion_service)):
    try:
        service.projects.get(project_id)
        return {"data": [DocumentResponse.model_validate(item) for item in service.documents.list(project_id)]}
    except ProjectNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Project not found") from exc
    except SupabaseRequestError as exc:
        raise HTTPException(status_code=503, detail="Database service is unavailable") from exc


@router.get("/{document_id}", response_model=DocumentEnvelope)
def get_document(
    project_id: UUID, document_id: UUID,
    service: DocumentIngestionService = Depends(get_document_ingestion_service),
):
    try:
        return {"data": DocumentResponse.model_validate(service.documents.get(project_id, document_id))}
    except DocumentNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Document not found") from exc
    except SupabaseRequestError as exc:
        raise HTTPException(status_code=503, detail="Database service is unavailable") from exc
