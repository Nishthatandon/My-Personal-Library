
import hashlib
import logging
import os
import re
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

from my_personal_library.config import settings


logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
CHUNK_SIZE = 1024 * 1024  # 1 MB


class StorageError(Exception):
    """Raised when a file cannot be stored safely."""


class FileTooLargeError(StorageError):
    """Raised when an upload exceeds the configured size limit."""


@dataclass(frozen=True)
class StoredFile:
    stored_filename: str
    storage_path: str
    size_bytes: int
    sha256: str


class LocalDocumentStorage:
    def __init__(
        self,
        storage_dir: Path,
        max_file_size_bytes: int,
    ) -> None:
        self.storage_dir = storage_dir
        self.max_file_size_bytes = max_file_size_bytes

        if max_file_size_bytes <= 0:
            raise ValueError("Maximum file size must be positive.")

    def store(
        self,
        source: BinaryIO,
        original_filename: str,
    ) -> StoredFile:
        """
        Store a file using a generated filename.

        The file is first written to a temporary path. It is moved
        to its final path only after writing and hashing succeed.
        """

        self.storage_dir.mkdir(parents=True, exist_ok=True)

        # Preserve only a simple, safe extension.
        supplied_extension = Path(original_filename).suffix.lower()
        extension = (
            supplied_extension
            if re.fullmatch(r"\.[a-z0-9]{1,10}", supplied_extension)
            else ""
        )

        stored_filename = f"{uuid.uuid4().hex}{extension}"

        final_path = self.storage_dir / stored_filename
        temporary_path = self.storage_dir / f".{stored_filename}.uploading"

        sha256 = hashlib.sha256()
        total_size = 0
        logger.info("******Saving the file at : %s", final_path.resolve())
        try:
            with temporary_path.open("xb") as destination:
                while True:
                    chunk = source.read(CHUNK_SIZE)

                    if not chunk:
                        break

                    total_size += len(chunk)

                    if total_size > self.max_file_size_bytes:
                        raise FileTooLargeError(
                            "The uploaded file exceeds the configured size limit."
                        )

                    sha256.update(chunk)
                    destination.write(chunk)

                destination.flush()
                os.fsync(destination.fileno())

            # Publish the file only after the complete write succeeds.
            os.replace(temporary_path, final_path)
            logger.info("******Saved the file at : %s", final_path.resolve())
            return StoredFile(
                stored_filename=stored_filename,
                storage_path=stored_filename,
                size_bytes=total_size,
                sha256=sha256.hexdigest(),
            )

        except Exception:
            temporary_path.unlink(missing_ok=True)
            final_path.unlink(missing_ok=True)
            raise

    
    def delete(self, storage_path: str) -> None:
        """
        Delete a file stored by this service.

        Only permits deletion of files directly inside the
        configured storage directory.
        """
        storage_root = self.storage_dir.resolve()
        target = (storage_root / storage_path).resolve()

        if target.parent != storage_root:
            raise StorageError("Invalid storage path.")

        target.unlink(missing_ok=True)


document_storage = LocalDocumentStorage(
    storage_dir=settings.storage_dir,
    max_file_size_bytes=settings.max_upload_size_bytes,
)

