
from io import BytesIO
from zipfile import ZipFile

import pytest

from my_personal_library.services.file_validation import (
    FileValidationError,
    validate_file,
)


def create_office_file(required_file: str) -> BytesIO:
    buffer = BytesIO()

    with ZipFile(buffer, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr(required_file, "<document/>")

    buffer.seek(0)
    return buffer


def test_valid_pdf():
    source = BytesIO(b"%PDF-1.7\nexample content")

    result = validate_file(source, "report.pdf")

    assert result.extension == ".pdf"
    assert result.mime_type == "application/pdf"


def test_reject_unsupported_extension():
    source = BytesIO(b"some content")

    with pytest.raises(FileValidationError):
        validate_file(source, "program.exe")


def test_reject_invalid_pdf_signature():
    source = BytesIO(b"not a pdf")

    with pytest.raises(FileValidationError):
        validate_file(source, "report.pdf")


def test_valid_docx_structure():
    source = create_office_file("word/document.xml")

    result = validate_file(source, "report.docx")

    assert result.extension == ".docx"


def test_reject_invalid_docx_structure():
    source = create_office_file("xl/workbook.xml")

    with pytest.raises(FileValidationError):
        validate_file(source, "report.docx")


def test_valid_text_file():
    source = BytesIO("Hello Personal Library".encode("utf-8"))

    result = validate_file(source, "notes.txt")

    assert result.extension == ".txt"


def test_reject_binary_content_as_text():
    source = BytesIO(b"hello\x00world")

    with pytest.raises(FileValidationError):
        validate_file(source, "notes.txt")


def test_validation_restores_stream_position():
    source = BytesIO(b"%PDF-1.7\nexample content")
    source.seek(5)

    validate_file(source, "report.pdf")

    assert source.tell() == 5