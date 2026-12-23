
from fastapi import FastAPI, HTTPException

from my_personal_library.config import settings
from my_personal_library.database.session import (
    check_database_connection
)


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="A private, AI-powered personal knowledge library."
)


@app.get("/")
def root():
    return {
        "message": "Welcome to My Personal Library",
        "version": settings.APP_VERSION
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
