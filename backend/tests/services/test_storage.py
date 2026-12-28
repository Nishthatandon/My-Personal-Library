
import hashlib
from io import BytesIO

import pytest

from my_personal_library.services.storage import (
    FileTooLargeError,
    LocalDocumentStorage,
)


def test_store_file_successfully(tmp_path):
    content = b"My first personal library document."

    storage = LocalDocumentStorage(
        storage_dir=tmp_path,
        max_file_size_bytes=1024,
    )

    result = storage.store(
        source=BytesIO(content),
        original_filename="notes.txt",
    )

    stored_file = tmp_path / result.stored_filename

    assert stored_file.exists()
    assert stored_file.read_bytes() == content
    assert result.storage_path == result.stored_filename
    assert result.size_bytes == len(content)
    assert result.sha256 == hashlib.sha256(content).hexdigest()
    assert result.stored_filename.endswith(".txt")


def test_store_file_rejects_oversized_file(tmp_path):
    content = b"x" * 20

    storage = LocalDocumentStorage(
        storage_dir=tmp_path,
        max_file_size_bytes=10,
    )

    with pytest.raises(FileTooLargeError):
        storage.store(
            source=BytesIO(content),
            original_filename="large.txt",
        )

    assert list(tmp_path.iterdir()) == []


def test_store_file_generates_unique_names(tmp_path):
    storage = LocalDocumentStorage(
        storage_dir=tmp_path,
        max_file_size_bytes=1024,
    )

    first = storage.store(
        source=BytesIO(b"first"),
        original_filename="notes.txt",
    )

    second = storage.store(
        source=BytesIO(b"second"),
        original_filename="notes.txt",
    )

    assert first.stored_filename != second.stored_filename
    assert (tmp_path / first.stored_filename).exists()
    assert (tmp_path / second.stored_filename).exists()


def test_store_file_does_not_trust_original_path(tmp_path):
    storage = LocalDocumentStorage(
        storage_dir=tmp_path,
        max_file_size_bytes=1024,
    )

    result = storage.store(
        source=BytesIO(b"safe content"),
        original_filename="../../outside.txt",
    )

    stored_file = tmp_path / result.stored_filename

    assert stored_file.exists()
    assert stored_file.parent == tmp_path
    assert result.stored_filename.endswith(".txt")