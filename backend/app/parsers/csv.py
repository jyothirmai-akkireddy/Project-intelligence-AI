from io import BytesIO

import pandas as pd

from app.parsers.base import DocumentExtractionError, ExtractedDocument, require_text


class CsvParser:
    def extract(self, content: bytes) -> ExtractedDocument:
        try:
            frame = pd.read_csv(BytesIO(content), dtype=str, keep_default_na=False)
        except Exception as exc:
            raise DocumentExtractionError("The CSV file is corrupted or unreadable") from exc
        if not len(frame.columns) or frame.empty:
            raise DocumentExtractionError("The CSV contains no data rows")
        text = frame.to_csv(index=False).strip()
        return require_text(text, {"row_count": len(frame), "columns": [str(c) for c in frame.columns]})
