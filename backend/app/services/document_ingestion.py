import hashlib
import re
from dataclasses import dataclass
from pathlib import PurePath
from uuid import UUID, uuid4

from app.parsers.base import DocumentExtractionError
from app.parsers.factory import parser_for
from app.rag.chunking import TextChunker
from app.rag.embeddings import Embedder, EmbeddingError
from app.services.chunk_repository import ChunkRepository
from app.services.document_repository import DocumentRepository, DuplicateDocumentError
from app.services.project_repository import ProjectRepository

MAX_FILE_SIZE = 20 * 1024 * 1024
ALLOWED_TYPES = {
    "pdf": {"application/pdf"},
    "docx": {"application/vnd.openxmlformats-officedocument.wordprocessingml.document"},
    "csv": {"text/csv", "application/csv", "application/vnd.ms-excel", "text/plain"},
    "txt": {"text/plain"},
}


class DocumentValidationError(ValueError):
    pass


@dataclass(frozen=True)
class UploadCandidate:
    filename: str
    content_type: str
    content: bytes
    file_type: str
    content_hash: str


def validate_upload(filename: str | None, content_type: str | None, content: bytes) -> UploadCandidate:
    cleaned = PurePath((filename or "").replace("\\", "/")).name
    if not cleaned or cleaned in {".", ".."}:
        raise DocumentValidationError("A valid filename is required")
    if len(cleaned) > 255 or re.search(r"[\x00-\x1f]", cleaned):
        raise DocumentValidationError("The filename is invalid")
    if not content:
        raise DocumentValidationError("The uploaded file is empty")
    if len(content) > MAX_FILE_SIZE:
        raise DocumentValidationError("The file exceeds the 20 MiB limit")
    file_type = PurePath(cleaned).suffix.lower().lstrip(".")
    if file_type not in ALLOWED_TYPES:
        raise DocumentValidationError("Supported file types are PDF, DOCX, CSV and TXT")
    media_type = (content_type or "").lower().split(";", 1)[0].strip()
    if media_type not in ALLOWED_TYPES[file_type]:
        raise DocumentValidationError("The file extension and content type do not match")
    return UploadCandidate(cleaned, media_type, content, file_type, hashlib.sha256(content).hexdigest())


class DocumentIngestionService:
    def __init__(
        self, documents: DocumentRepository, projects: ProjectRepository,
        chunks: ChunkRepository | None = None, chunker: TextChunker | None = None,
        embedder: Embedder | None = None,
    ):
        self.documents = documents
        self.projects = projects
        self.chunks = chunks
        self.chunker = chunker or TextChunker()
        self.embedder = embedder

    def ingest(self, project_id: UUID, candidate: UploadCandidate) -> dict:
        self.projects.get(project_id)
        duplicate = self.documents.find_duplicate(project_id, candidate.content_hash)
        if duplicate:
            raise DuplicateDocumentError(str(duplicate["id"]))

        document_id = uuid4()
        storage_path = f"{project_id}/{document_id}/{candidate.filename}"
        record = self.documents.create({
            "id": str(document_id), "project_id": str(project_id), "filename": candidate.filename,
            "file_type": candidate.file_type, "file_size": len(candidate.content),
            "storage_path": storage_path, "content_hash": candidate.content_hash, "status": "pending",
        })
        try:
            self.documents.upload(storage_path, candidate.content, candidate.content_type)
            extracted = parser_for(candidate.file_type).extract(candidate.content)
            record = self.documents.update(document_id, {
                "status": "processing", "error_message": None,
                "extracted_text": extracted.text, "extraction_metadata": extracted.metadata,
            })
            if self.chunks is not None:
                chunks = self.chunker.split(extracted.text, extracted.metadata)
                if not chunks:
                    raise DocumentExtractionError("The document contains no chunkable text")
                embeddings = self.embedder.embed([chunk.content for chunk in chunks]) if self.embedder else None
                self.chunks.create_many(document_id, project_id, chunks, embeddings)
                if embeddings is not None:
                    record = self.documents.update(document_id, {
                        "status": "indexed", "error_message": None,
                    })
            return record
        except Exception as exc:
            message = str(exc) if isinstance(exc, (DocumentExtractionError, EmbeddingError)) else "Document processing failed"
            self.documents.update(document_id, {"status": "failed", "error_message": message[:1000]})
            raise
