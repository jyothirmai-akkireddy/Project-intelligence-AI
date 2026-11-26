from app.parsers.base import DocumentParser
from app.parsers.csv import CsvParser
from app.parsers.docx import DocxParser
from app.parsers.pdf import PdfParser
from app.parsers.text import TextParser

PARSERS: dict[str, DocumentParser] = {
    "pdf": PdfParser(), "docx": DocxParser(), "csv": CsvParser(), "txt": TextParser(),
}


def parser_for(file_type: str) -> DocumentParser:
    return PARSERS[file_type]
