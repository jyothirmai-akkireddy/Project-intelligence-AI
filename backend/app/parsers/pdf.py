import fitz

from app.parsers.base import DocumentExtractionError, ExtractedDocument, require_text


class PdfParser:
    def extract(self, content: bytes) -> ExtractedDocument:
        try:
            with fitz.open(stream=content, filetype="pdf") as document:
                pages = [page.get_text("text").strip() for page in document]
        except Exception as exc:
            raise DocumentExtractionError("The PDF is corrupted or unreadable") from exc
        return require_text(
            "\n\n".join(page for page in pages if page),
            {"page_count": len(pages), "page_character_counts": [len(page) for page in pages]},
        )
