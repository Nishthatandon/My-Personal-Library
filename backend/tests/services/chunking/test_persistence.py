import uuid

import pytest
from sqlalchemy import select

from my_personal_library.models import Document, DocumentChunk, DocumentStatus
from my_personal_library.services.chunking.chunker import (
    ChunkingConfig,
    TextChunker,
    TextChunk,
)
from my_personal_library.services.chunking.persistence import (
    DocumentNotFoundError,
    EmptyDocumentContentError,
    persist_document_chunks,
    persist_chunks,
)


def create_document(db_session):
    document = Document(
        id=uuid.uuid4(),
        original_filename="test_document.txt",
        stored_filename=f"{uuid.uuid4().hex}.txt",
        file_extension=".txt",
        mime_type="text/plain",
        size_bytes=1000,
        sha256=uuid.uuid4().hex,
        storage_path=f"{uuid.uuid4().hex}.txt",
        status=DocumentStatus.UPLOADED,
    )

    db_session.add(document)
    db_session.flush()

    return document


def get_document_chunks(db_session, document_id):
    statement = (
        select(DocumentChunk)
        .where(DocumentChunk.document_id == document_id)
        .order_by(DocumentChunk.chunk_index)
    )

    return db_session.scalars(statement).all()


@pytest.fixture
def chunker():
    return TextChunker(
        ChunkingConfig(
            chunk_size=100,
            chunk_overlap=20,
        )
    )


def test_persist_document_chunks(db_session, chunker):
    document = create_document(db_session)

    text = "This is a sample document about RAG. " * 20

    chunks = persist_document_chunks(
        db=db_session,
        document_id=document.id,
        text=text,
        chunker=chunker,
    )

    db_session.commit()

    saved_chunks = get_document_chunks(db_session, document.id)

    assert len(chunks) > 1
    assert len(saved_chunks) == len(chunks)

    for index, chunk in enumerate(saved_chunks):
        assert chunk.chunk_index == index
        assert chunk.content.strip()
        assert chunk.start_char < chunk.end_char


def test_persist_chunks_preserves_metadata(db_session, chunker):
    document = create_document(db_session)

    metadata = {
        "source": "test_document.txt",
        "section": "Introduction",
    }

    persist_document_chunks(
        db=db_session,
        document_id=document.id,
        text="This is some sample document content.",
        metadata=metadata,
        chunker=chunker,
    )

    db_session.commit()

    saved_chunks = get_document_chunks(db_session, document.id)

    assert saved_chunks[0].metadata_json == metadata


def test_existing_chunks_are_replaced(db_session, chunker):
    document = create_document(db_session)

    old_text = "Old document content. " * 20
    new_text = "New document content. " * 20

    persist_document_chunks(
        db=db_session,
        document_id=document.id,
        text=old_text,
        chunker=chunker,
    )

    db_session.commit()

    old_chunks = get_document_chunks(db_session, document.id)
    old_count = len(old_chunks)

    persist_document_chunks(
        db=db_session,
        document_id=document.id,
        text=new_text,
        chunker=chunker,
    )

    db_session.commit()

    new_chunks = get_document_chunks(db_session, document.id)

    assert len(new_chunks) > 0
    assert all("New document content" in chunk.content for chunk in new_chunks)
    assert all("Old document content" not in chunk.content for chunk in new_chunks)

    # Ensure replacement actually occurred.
    assert old_chunks[0].content != new_chunks[0].content


def test_nonexistent_document_raises_error(db_session, chunker):
    with pytest.raises(DocumentNotFoundError):
        persist_document_chunks(
            db=db_session,
            document_id=uuid.uuid4(),
            text="Some document content.",
            chunker=chunker,
        )


@pytest.mark.parametrize("text", ["", "   ", "\n  \t"])
def test_empty_content_raises_error(db_session, chunker, text):
    document = create_document(db_session)

    with pytest.raises(EmptyDocumentContentError):
        persist_document_chunks(
            db=db_session,
            document_id=document.id,
            text=text,
            chunker=chunker,
        )


def test_rollback_preserves_existing_chunks(db_session, chunker):
    document = create_document(db_session)

    old_text = "Original content. " * 20
    new_text = "Replacement content. " * 20

    persist_document_chunks(
        db=db_session,
        document_id=document.id,
        text=old_text,
        chunker=chunker,
    )

    db_session.commit()

    old_chunks = get_document_chunks(db_session, document.id)
    old_contents = [chunk.content for chunk in old_chunks]

    # Replace the existing chunks, but do not commit.
    persist_document_chunks(
        db=db_session,
        document_id=document.id,
        text=new_text,
        chunker=chunker,
    )

    db_session.rollback()

    restored_chunks = get_document_chunks(db_session, document.id)
    restored_contents = [chunk.content for chunk in restored_chunks]

    assert restored_contents == old_contents

def test_persist_chunks_rejects_nonexistent_document(db_session):
    chunks = [
        TextChunk(
            content="Some content.",
            chunk_index=0,
            start_char=0,
            end_char=13,
            metadata={"page_number": 1},
        )
    ]

    with pytest.raises(DocumentNotFoundError):
        persist_chunks(
            db=db_session,
            document_id=uuid.uuid4(),
            chunks=chunks,
        )

def test_persist_chunks_rejects_empty_list(db_session):
    document = create_document(db_session)

    with pytest.raises(EmptyDocumentContentError):
        persist_chunks(
            db=db_session,
            document_id=document.id,
            chunks=[],
        )

def test_persist_chunks_preserves_page_metadata(db_session):
    document = create_document(db_session)

    chunks = [
        TextChunk(
            content="Content from page one.",
            chunk_index=0,
            start_char=0,
            end_char=23,
            metadata={"page_number": 1},
        ),
        TextChunk(
            content="Content from page two.",
            chunk_index=1,
            start_char=0,
            end_char=23,
            metadata={"page_number": 2},
        ),
    ]

    persisted_chunks = persist_chunks(
        db=db_session,
        document_id=document.id,
        chunks=chunks,
    )

    db_session.commit()

    saved_chunks = get_document_chunks(db_session, document.id)

    assert len(persisted_chunks) == 2
    assert len(saved_chunks) == 2

    assert saved_chunks[0].chunk_index == 0
    assert saved_chunks[0].metadata_json == {"page_number": 1}

    assert saved_chunks[1].chunk_index == 1
    assert saved_chunks[1].metadata_json == {"page_number": 2}