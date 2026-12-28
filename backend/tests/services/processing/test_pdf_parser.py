import fitz
import pytest

from my_personal_library.services.processing.base import (
    DocumentParsingError,
)
from my_personal_library.services.processing.pdf_parser import PDFParser


@pytest.fixture
def pdf_parser():
    return PDFParser()


def test_extract_text_from_pdf(pdf_parser, tmp_path):

    pdf_path = tmp_path / "sample.pdf"

    pdf = fitz.open()

    page1 = pdf.new_page()
    page1.insert_text((50, 50), "Introduction to RAG")

    page2 = pdf.new_page()
    page2.insert_text((50, 50), "Vector databases")

    pdf.save(pdf_path)
    pdf.close()

    result = pdf_parser.parse(pdf_path)

    assert len(result) == 2

    assert result[0].content == "Introduction to RAG"
    assert result[0].metadata["page_number"] == 1

    assert result[1].content == "Vector databases"
    assert result[1].metadata["page_number"] == 2


def test_pdf_with_empty_pages(pdf_parser, tmp_path):

    pdf_path = tmp_path / "empty.pdf"

    pdf = fitz.open()
    pdf.new_page()
    pdf.save(pdf_path)
    pdf.close()

    with pytest.raises(DocumentParsingError):
        pdf_parser.parse(pdf_path)


def test_missing_pdf(pdf_parser, tmp_path):

    pdf_path = tmp_path / "missing.pdf"

    with pytest.raises(DocumentParsingError):
        pdf_parser.parse(pdf_path)


def test_invalid_pdf(pdf_parser, tmp_path):

    pdf_path = tmp_path / "invalid.pdf"
    pdf_path.write_text("This is not a PDF")

    with pytest.raises(DocumentParsingError):
        pdf_parser.parse(pdf_path)