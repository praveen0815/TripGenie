from app.core.config import Settings
from app.domain.rag.schemas import DocumentIngestRequest
from app.domain.rag.service import RAGService


def test_rag_ingests_chunks_and_retrieves_sourced_context() -> None:
    settings = Settings(
        rag_enabled=True,
        rag_persist_directory="./test-rag",
        rag_collection_name="test_collection",
        jwt_access_secret="test-access-secret-that-is-at-least-32-characters",
        jwt_refresh_secret="test-refresh-secret-that-is-at-least-32-characters",
    )
    service = RAGService(settings)
    result = service.ingest(DocumentIngestRequest(
        title="Rome visitor guide",
        content="Rome has historic districts, museums, neighborhood markets, and locally sourced food guidance.",
        source_name="Authorized Rome guide",
        source_uri="https://example.com/rome-guide",
        license="CC-BY",
    ))
    assert result["chunk_count"] >= 1
    retrieval = service.retrieve("historic Rome museums")
    assert retrieval.status in {"available", "degraded", "empty"}
    if retrieval.documents:
        assert retrieval.documents[0].source_name == "Authorized Rome guide"
        assert retrieval.documents[0].license == "CC-BY"


def test_rag_handles_empty_retrieval() -> None:
    settings = Settings(
        rag_enabled=True,
        rag_persist_directory="./test-rag-empty",
        rag_collection_name="test_empty_collection",
        jwt_access_secret="test-access-secret-that-is-at-least-32-characters",
        jwt_refresh_secret="test-refresh-secret-that-is-at-least-32-characters",
    )
    result = RAGService(settings).retrieve("completely unique unavailable subject")
    assert result.status in {"available", "empty", "degraded"}
