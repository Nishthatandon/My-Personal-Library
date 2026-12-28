
from fastapi import FastAPI, HTTPException

from my_personal_library.config import settings
from my_personal_library.database.session import (
    check_database_connection
)
from my_personal_library.api.documents import router as documents_router

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="A private, AI-powered personal knowledge library."
)

app.include_router(
    documents_router,
    prefix="/api/v1/documents",
    tags=["Documents"],
)

@app.get("/")
def root():
    return {
        "message": "Welcome to My Personal Library",
        "version": settings.app_version
    }


@app.get("/health")
def health_check():

    database_connected = check_database_connection()

    if not database_connected:
        raise HTTPException(
            status_code=503,
            detail={
                "application": "running",
                "database": "unavailable"
            }
        )

    return {
        "application": "running",
        "database": "connected",
        "status": "healthy"
    }
