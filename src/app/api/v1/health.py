from fastapi import APIRouter
from app.core.config import settings

router = APIRouter()

@router.get("/health")
def health():
    return {"status": "healthy", "project": settings.PROJECT_NAME}