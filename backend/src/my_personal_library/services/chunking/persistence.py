
from uuid import UUID

from sqlalchemy import delete
from sqlalchemy.orm import Session

from my_personal_library.models.document import Document
from my_personal_library.models.document_chunk import DocumentChunk
from my_personal_library.services.chunking.chunker import (
    TextChunk,
    TextChunker,
)


class DocumentNotFoundError(Exception):
    """Raised when the parent document does not exist."""


class EmptyDocumentContentError(Exception):
    """Raised when there is no content to persist."""


def persist_chunks(
    db: Session,
    document_id: UUID,
    chunks: list[TextChunk],
) -> list[DocumentChunk]:
    """
    Persist pre-created chunks for a document.

    Existing chunks are replaced.
    The caller is responsible for committing or rolling back.
    """
    document = db.get(Document, document_id)

    if document is None:
        raise DocumentNotFoundError(
            f"Document {document_id} does not exist."
        )

    if not chunks:
        raise EmptyDocumentContentError(
            "No chunks were provided for persistence."
        )

    db.execute(
        delete(DocumentChunk).where(
            DocumentChunk.document_id == document_id
        )
    )

    db_chunks = [
        DocumentChunk(
            document_id=document_id,
            chunk_index=chunk.chunk_index,
            content=chunk.content,
            start_char=chunk.start_char,
            end_char=chunk.end_char,
            metadata_json=chunk.metadata,
        )
        for chunk in chunks
    ]

    db.add_all(db_chunks)
    db.flush()

    return db_chunks


def persist_document_chunks(
    db: Session,
    document_id: UUID,
    text: str,
    metadata: dict | None = None,
    chunker: TextChunker | None = None,
) -> list[DocumentChunk]:
    """
    Split extracted document text and persist its chunks.
    """
    text_chunker = chunker or TextChunker()

    chunks = text_chunker.chunk(
        text=text,
        metadata=metadata,
    )

    return persist_chunks(
        db=db,
        document_id=document_id,
        chunks=chunks,
    )
