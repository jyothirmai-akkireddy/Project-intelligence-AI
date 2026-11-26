from app.parsers.base import DocumentExtractionError, ExtractedDocument, require_text


class TextParser:
    def extract(self, content: bytes) -> ExtractedDocument:
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise DocumentExtractionError("TXT files must use UTF-8 encoding") from exc
        return require_text(text, {"encoding": "utf-8", "line_count": len(text.splitlines())})
