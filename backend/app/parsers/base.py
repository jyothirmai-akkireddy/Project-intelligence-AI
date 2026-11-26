from dataclasses import dataclass
from typing import Any, Protocol


class DocumentExtractionError(ValueError):
    pass


@dataclass(frozen=True)
class ExtractedDocument:
    text: str
    metadata: dict[str, Any]


class DocumentParser(Protocol):
    def extract(self, content: bytes) -> ExtractedDocument: ...


def require_text(text: str, metadata: dict[str, Any]) -> ExtractedDocument:
    normalized = text.strip()
    if not normalized:
        raise DocumentExtractionError("The document contains no extractable text")
    return ExtractedDocument(text=normalized, metadata=metadata)
