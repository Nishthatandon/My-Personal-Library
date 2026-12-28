import logging
from pathlib import Path

import fitz

from my_personal_library.services.processing.base import (
    BaseParser,
    DocumentParsingError,
    ParsedContent,
)

logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)

class PDFParser(BaseParser):

    def parse(self, file_path: Path) -> list[ParsedContent]:

        if not file_path.exists():
            raise DocumentParsingError("PDF file does not exist.")

        if not file_path.is_file():
            raise DocumentParsingError("Provided path is not a file.")

        parsed_pages: list[ParsedContent] = []

        try:
            with fitz.open(file_path) as pdf:

                if pdf.is_encrypted:
                    raise DocumentParsingError(
                        "Password-protected PDFs are not supported yet."
                    )

                for page_number, page in enumerate(pdf, start=1):

                    text = page.get_text("text").strip()

                    if not text:
                        continue

                    parsed_pages.append(
                        ParsedContent(
                            content=text,
                            metadata={
                                "page_number": page_number,
                            },
                        )
                    )

        except DocumentParsingError:
            raise

        except Exception as exc:
            logger.exception(
                "Failed to parse PDF: %s",
                file_path.name,
            )
            raise DocumentParsingError(
                "Unable to extract text from PDF."
            ) from exc

        if not parsed_pages:
            raise DocumentParsingError(
                "No extractable text found in PDF. "
                "The document may contain scanned images."
            )

        logger.info(
            "PDF parsed successfully. File: %s | Pages with text: %d",
            file_path.name,
            len(parsed_pages),
        )

        return parsed_pages