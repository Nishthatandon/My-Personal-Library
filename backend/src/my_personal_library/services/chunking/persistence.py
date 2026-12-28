
from uuid import UUID

from sqlalchemy import delete
from sqlalchemy.orm import Session

from my_personal_library.models.document import Document
from my_personal_library.models.document_chunk import DocumentChunk
from my_personal_library.services.chunking.chunker import (
    TextChunker,
)


class DocumentNotFoundError(Exception):
    """Raised when the parent document does not exist."""


class EmptyDocumentContentError(Exception):
    """Raised when there is no content to persist."""


def persist_document_chunks(
    db: Session,
    document_id: UUID,
    text: str,
    metadata: dict | None = None,
    chunker: TextChunker | None = None,
) -> list[DocumentChunk]:
    """
    Split extracted document text and persist its chunks.

    Existing chunks for this document are replaced.
    The caller is responsible for committing or rolling back
    the database transaction.
    """

    # 1. Verify that the parent document exists.
    document = db.get(Document, document_id)

    if document is None:
        raise DocumentNotFoundError(
            f"Document {document_id} does not exist."
        )

    # 2. Split the extracted text.
    text_chunker = chunker or TextChunker()

    chunks = text_chunker.chunk(
        text=text,
        metadata=metadata,
    )

    if not chunks:
        raise EmptyDocumentContentError(
            "No text content was available for chunking."
        )

    # 3. Remove existing chunks for this document.
    db.execute(
        delete(DocumentChunk).where(
            DocumentChunk.document_id == document_id
        )
    )

    # 4. Convert TextChunk objects into database models.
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

    # 5. Add and flush the records.
    db.add_all(db_chunks)
    db.flush()

    return db_chunks
