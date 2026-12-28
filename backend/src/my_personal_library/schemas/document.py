
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from my_personal_library.models.document import DocumentStatus


class DocumentResponse(BaseModel):
    id: UUID
    original_filename: str
    file_extension: str
    mime_type: str
    size_bytes: int
    sha256: str
    status: DocumentStatus
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)




class DocumentUpdate(BaseModel):
    original_filename: str | None = Field(
        default=None,
        min_length=1,
        max_length=255,
    )
    description: str | None = Field(
        default=None,
        max_length=2000,
    )

    model_config = ConfigDict(extra="forbid")