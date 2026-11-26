from io import BytesIO

import fitz
import pytest
from docx import Document

from app.parsers.base import DocumentExtractionError
from app.parsers.factory import parser_for


def make_pdf(text: str = "Project deadline Friday") -> bytes:
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), text)
    content = document.tobytes()
    document.close()
    return content


def make_docx(text: str = "Scope and deliverables") -> bytes:
    output = BytesIO()
    document = Document()
    document.add_paragraph(text)
    document.save(output)
    return output.getvalue()


def test_pdf_extraction():
    result = parser_for("pdf").extract(make_pdf())
    assert "deadline" in result.text
    assert result.metadata["page_count"] == 1


def test_docx_extraction():
    result = parser_for("docx").extract(make_docx())
    assert "deliverables" in result.text
    assert result.metadata["paragraph_count"] == 1


def test_csv_extraction():
    result = parser_for("csv").extract(b"task,owner\nBuild,Ada\nTest,Lin\n")
    assert "Build,Ada" in result.text
    assert result.metadata == {"row_count": 2, "columns": ["task", "owner"]}


def test_txt_extraction():
    result = parser_for("txt").extract("Risk: delayed API\nAction: review".encode())
    assert "delayed API" in result.text
    assert result.metadata["line_count"] == 2


@pytest.mark.parametrize("file_type,content", [
    ("pdf", b"not pdf"), ("docx", b"not docx"), ("csv", b"\xff\xfe\x00"), ("txt", b"\xff"),
])
def test_corrupted_or_unreadable_files(file_type, content):
    with pytest.raises(DocumentExtractionError):
        parser_for(file_type).extract(content)


@pytest.mark.parametrize("file_type,content", [("txt", b"  \n"), ("csv", b"header\n")])
def test_empty_extracted_content(file_type, content):
    with pytest.raises(DocumentExtractionError):
        parser_for(file_type).extract(content)
