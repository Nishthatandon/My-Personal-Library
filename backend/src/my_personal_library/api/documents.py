
import logging
from pathlib import PurePosixPath
from uuid import uuid4, UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status, Response, Query
from sqlalchemy.orm import Session

from my_personal_library.database.session import get_db
from my_personal_library.models.document import Document, DocumentStatus
from my_personal_library.schemas.document import DocumentResponse, DocumentUpdate
from my_personal_library.services.file_validation import (
    FileValidationError,
    validate_file,
)
from my_personal_library.services.storage import (
    FileTooLargeError,
    StorageError,
    document_storage,
)


logger = logging.getLogger(__name__)

router = APIRouter()


def get_safe_original_filename(filename: str) -> str:
    """
    Extract a display filename without directory components.
    Handles both Windows and POSIX path separators.
    """
    filename = filename.replace("\\", "/")
    safe_name = PurePosixPath(filename).name

    if not safe_name or safe_name in {".", ".."}:
        raise HTTPException(
            status_code=400,
            detail="Invalid filename.",
        )

    if len(safe_name) > 255:
        raise HTTPException(
            status_code=400,
            detail="Filename is too long.",
        )

    return safe_name


@router.post(
    "",
    response_model=DocumentResponse,
    status_code=201,
)
def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="A filename is required.",
        )

    original_filename = get_safe_original_filename(file.filename)

    stored_file = None

    try:
        # 1. Validate the actual file content.
        file_type = validate_file(
            source=file.file,
            filename=original_filename,
        )

        # 2. Store the file locally.
        stored_file = document_storage.store(
            source=file.file,
            original_filename=original_filename,
        )

        # 3. Create the database record.
        document = Document(
            id=uuid4(),
            original_filename=original_filename,
            stored_filename=stored_file.stored_filename,
            file_extension=file_type.extension,
            mime_type=file_type.mime_type,
            size_bytes=stored_file.size_bytes,
            sha256=stored_file.sha256,
            storage_path=stored_file.storage_path,
            status=DocumentStatus.UPLOADED,
        )

        db.add(document)

        # Flush sends the INSERT to PostgreSQL without committing.
        db.flush()

        # Load database-generated values such as created_at.
        db.refresh(document)

        # Commit only after the record is successfully prepared.
        db.commit()

        return document

    except FileValidationError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except FileTooLargeError as exc:
        raise HTTPException(
            status_code=413,
            detail=str(exc),
        ) from exc

    except StorageError as exc:
        logger.exception("Document storage failed")

        raise HTTPException(
            status_code=500,
            detail="Unable to store the uploaded document.",
        ) from exc

    except Exception as exc:
        db.rollback()

        # Compensate for a failed database operation.
        if stored_file is not None:
            try:
                document_storage.delete(stored_file.storage_path)
            except Exception:
                logger.exception(
                    "Failed to clean up stored file after database failure"
                )

        logger.exception("Document upload failed")

        raise HTTPException(
            status_code=500,
            detail="Unable to process the document upload.",
        ) from exc

    finally:
        file.file.close()

@router.get(
    "/",
    response_model=list[DocumentResponse],
    status_code=status.HTTP_200_OK,
) 
def list_documents(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[DocumentResponse]:
    documents = db.query(Document).order_by(Document.created_at.desc()).offset(offset).limit(limit).all()
    
    return documents





@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
    status_code=status.HTTP_200_OK,
)
def get_document(
    document_id: UUID,
    db: Session = Depends(get_db)
):
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )
    return document


@router.patch(
    "/{document_id}",
    response_model=DocumentResponse,
    status_code=status.HTTP_200_OK,
)
def update_document(
    document_id: UUID,
    payload: DocumentUpdate,
    db: Session = Depends(get_db),
) -> DocumentResponse:

    document = db.get(Document, document_id)

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    update_data = payload.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields provided for update.",
        )

    if "original_filename" in update_data:
        filename = update_data["original_filename"].strip()

        if not filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Filename cannot be empty.",
            )

        document.original_filename = filename

    if "description" in update_data:
        description = update_data["description"]
        document.description = (
            description.strip() if description is not None else None
        )

    try:
        db.commit()
        db.refresh(document)
        return document

    except Exception as exc:
        db.rollback()
        logger.exception("Document update failed")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to update document.",
        ) from exc


@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_document(
    document_id: UUID,
    db: Session = Depends(get_db),
):
    document = db.get(Document, document_id)

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    try:
        # 2. Delete the physical file
        document_storage.delete(document.storage_path)

        # 3. Delete the database record
        db.delete(document)
        db.commit()

    except StorageError as exc:
        db.rollback()
        logger.exception("Failed to delete document from storage")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to delete the stored document.",
        ) from exc

    except Exception as exc:
        db.rollback()
        logger.exception("Document deletion failed")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to delete the document.",
        ) from exc

    # 4. HTTP 204 means successful deletion with no response body
    return Response(status_code=status.HTTP_204_NO_CONTENT)