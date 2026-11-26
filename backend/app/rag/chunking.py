from dataclasses import dataclass
from typing import Any


DEFAULT_CHUNK_SIZE = 800
DEFAULT_CHUNK_OVERLAP = 150


@dataclass(frozen=True)
class TextChunk:
    index: int
    content: str
    metadata: dict[str, Any]


class TextChunker:
    def __init__(self, chunk_size: int = DEFAULT_CHUNK_SIZE, overlap: int = DEFAULT_CHUNK_OVERLAP):
        if chunk_size <= 0:
            raise ValueError("chunk_size must be positive")
        if overlap < 0 or overlap >= chunk_size:
            raise ValueError("overlap must be non-negative and smaller than chunk_size")
        self.chunk_size = chunk_size
        self.overlap = overlap

    def split(self, text: str, source_metadata: dict[str, Any] | None = None) -> list[TextChunk]:
        if not text or not text.strip():
            return []

        chunks: list[TextChunk] = []
        start = 0
        while start < len(text):
            hard_end = min(start + self.chunk_size, len(text))
            end = self._boundary(text, start, hard_end)
            content_start, content_end = self._trimmed_bounds(text, start, end)
            if content_start < content_end:
                metadata = dict(source_metadata or {})
                metadata.update({
                    "char_start": content_start,
                    "char_end": content_end,
                    "chunk_size": content_end - content_start,
                })
                chunks.append(TextChunk(len(chunks), text[content_start:content_end], metadata))
            if end >= len(text):
                break
            next_start = max(0, end - self.overlap)
            start = next_start if next_start > start else end
        return chunks

    @staticmethod
    def _boundary(text: str, start: int, hard_end: int) -> int:
        if hard_end == len(text):
            return hard_end
        minimum = start + ((hard_end - start) // 2)
        for separator in ("\n\n", "\n", ". ", " "):
            position = text.rfind(separator, minimum, hard_end)
            if position >= minimum:
                return position + len(separator)
        return hard_end

    @staticmethod
    def _trimmed_bounds(text: str, start: int, end: int) -> tuple[int, int]:
        while start < end and text[start].isspace():
            start += 1
        while end > start and text[end - 1].isspace():
            end -= 1
        return start, end
