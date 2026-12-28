
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

import fitz


class FileValidationError(Exception):
    """Raised when an uploaded file is invalid or unsupported."""


@dataclass(frozen=True)
class FileType:
    extension: str
    mime_type: str


SUPPORTED_TYPES = {
    ".pdf": FileType(".pdf", "application/pdf"),
    ".docx": FileType(
        ".docx",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ),
    ".txt": FileType(".txt", "text/plain"),
    ".md": FileType(".md", "text/markdown"),
    ".pptx": FileType(
        ".pptx",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ),
    ".xlsx": FileType(
        ".xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ),
}


def validate_extension(filename: str) -> FileType:
    extension = Path(filename).suffix.lower()

    file_type = SUPPORTED_TYPES.get(extension)

    if file_type is None:
        raise FileValidationError("Unsupported file extension.")

    return file_type


def validate_file_signature(
    source: BinaryIO,
    extension: str,
) -> None:
    """
    Validate the file's content signature.

    Restores the original stream position after inspection.
    """
    original_position = source.tell()

    try:
        source.seek(0)

        if extension == ".pdf":
            header = source.read(5)

            if header != b"%PDF-":
                raise FileValidationError("Invalid PDF file signature.")

        elif extension in {".docx", ".pptx", ".xlsx"}:
            source.seek(0)

            try:
                with zipfile.ZipFile(source) as archive:
                    names = set(archive.namelist())

                    required_files = {
                        ".docx": {"[Content_Types].xml", "word/document.xml"},
                        ".pptx": {"[Content_Types].xml", "ppt/presentation.xml"},
                        ".xlsx": {"[Content_Types].xml", "xl/workbook.xml"},
                    }

                    if not required_files[extension].issubset(names):
                        raise FileValidationError(
                            "Invalid Office document structure."
                        )

                    if archive.testzip() is not None:
                        raise FileValidationError(
                            "Office document contains a corrupted ZIP entry."
                        )

            except zipfile.BadZipFile as exc:
                raise FileValidationError(
                    "Invalid Office document."
                ) from exc

        elif extension in {".txt", ".md"}:
            sample = source.read(8192)

            if b"\x00" in sample:
                raise FileValidationError(
                    "Text files cannot contain null bytes."
                )

            try:
                sample.decode("utf-8-sig")
            except UnicodeDecodeError as exc:
                raise FileValidationError(
                    "Text file must contain valid UTF-8 content."
                ) from exc

    finally:
        source.seek(original_position)


def validate_file(
    source: BinaryIO,
    filename: str,
) -> FileType:
    file_type = validate_extension(filename)

    validate_file_signature(
        source=source,
        extension=file_type.extension,
    )

    return file_type