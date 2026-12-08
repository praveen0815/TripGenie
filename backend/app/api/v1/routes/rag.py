from fastapi import APIRouter, Depends, Query

from app.core.config import get_settings
from app.domain.auth.dependencies import get_current_user
from app.domain.auth.models import User
from app.domain.rag.schemas import DocumentIngestRequest, RetrievalResult
from app.domain.rag.service import RAGService

router = APIRouter(prefix="/rag", tags=["rag"])

_rag_services: dict[str, RAGService] = {}


def get_rag_service() -> RAGService:
    settings = get_settings()
    key = f"{settings.rag_collection_name}:{settings.rag_persist_directory}"
    if key not in _rag_services:
        _rag_services[key] = RAGService(settings)
    return _rag_services[key]


@router.post("/documents")
def ingest_document(
    payload: DocumentIngestRequest,
    service: RAGService = Depends(get_rag_service),
    current_user: User = Depends(get_current_user),
) -> dict:
    return service.ingest(payload)


@router.get("/search", response_model=RetrievalResult)
def retrieve_context(
    q: str = Query(min_length=1, max_length=1000),
    limit: int = Query(default=5, ge=1, le=20),
    service: RAGService = Depends(get_rag_service),
    current_user: User = Depends(get_current_user),
) -> RetrievalResult:
    return service.retrieve(q, limit)
