from io import BytesIO

from docx import Document

from app.parsers.base import DocumentExtractionError, ExtractedDocument, require_text


class DocxParser:
    def extract(self, content: bytes) -> ExtractedDocument:
        try:
            document = Document(BytesIO(content))
            paragraphs = [p.text.strip() for p in document.paragraphs if p.text.strip()]
            table_rows = [
                " | ".join(cell.text.strip() for cell in row.cells)
                for table in document.tables for row in table.rows
            ]
        except Exception as exc:
            raise DocumentExtractionError("The DOCX file is corrupted or unreadable") from exc
        return require_text(
            "\n".join(paragraphs + table_rows),
            {"paragraph_count": len(paragraphs), "table_count": len(document.tables)},
        )
