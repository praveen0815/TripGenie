import hashlib
import math
import re
from typing import Iterable

from app.core.config import Settings
from app.domain.rag.schemas import (
    DocumentIngestRequest,
    RetrievalResult,
    RetrievedDocument,
)


class RAGService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.documents: dict[str, list[dict]] = {}
        self._collection = None
        self._embedding = None
        self._initialize()

    def _initialize(self) -> None:
        if not self.settings.rag_enabled:
            return
        try:
            import chromadb
            from sentence_transformers import SentenceTransformer

            client = chromadb.PersistentClient(path=self.settings.rag_persist_directory)
            self._collection = client.get_or_create_collection(
                name=self.settings.rag_collection_name,
                metadata={"hnsw:space": "cosine"},
            )
            self._embedding = SentenceTransformer(self.settings.embedding_model)
        except Exception:
            self._collection = None
            self._embedding = None

    def _chunks(self, content: str, size: int = 700, overlap: int = 100) -> list[str]:
        paragraphs = [paragraph.strip() for paragraph in re.split(r"\n\s*\n", content) if paragraph.strip()]
        chunks: list[str] = []
        for paragraph in paragraphs:
            words = paragraph.split()
            current = ""
            for word in words:
                candidate = f"{current} {word}".strip()
                if len(candidate) > size and current:
                    chunks.append(current)
                    tail = current.split()[-overlap:] if overlap else []
                    current = " ".join(tail + [word])
                else:
                    current = candidate
            if current:
                chunks.append(current)
        return chunks or [content[:size]]

    def _fallback_embedding(self, text: str) -> list[float]:
        digest = hashlib.sha256(text.lower().encode("utf-8")).digest()
        return [((byte - 127.5) / 127.5) for byte in digest]

    def ingest(self, document: DocumentIngestRequest) -> dict:
        chunks = self._chunks(document.content)
        document_id = hashlib.sha256(
            f"{document.source_name}:{document.title}:{document.content}".encode("utf-8")
        ).hexdigest()
        ingested = 0
        for index, chunk in enumerate(chunks):
            chunk_id = f"{document_id}:{index}"
            metadata = {
                "document_id": document_id,
                "title": document.title,
                "source_name": document.source_name,
                "source_uri": document.source_uri or "",
                "license": document.license,
            }
            if self._collection is not None:
                if self._embedding is not None:
                    embedding = self._embedding.encode(chunk).tolist()
                    self._collection.upsert(
                        ids=[chunk_id],
                        embeddings=[embedding],
                        documents=[chunk],
                        metadatas=[metadata],
                    )
                else:
                    self._collection.upsert(
                        ids=[chunk_id],
                        documents=[chunk],
                        metadatas=[metadata],
                    )
            else:
                self.documents.setdefault(document_id, []).append({
                    **metadata,
                    "chunk_id": chunk_id,
                    "chunk": chunk,
                })
            ingested += 1
        return {
            "document_id": document_id,
            "title": document.title,
            "chunk_count": ingested,
            "status": "available" if ingested else "empty",
        }

    def retrieve(self, query: str, limit: int = 5) -> RetrievalResult:
        if not self.settings.rag_enabled:
            return RetrievalResult(status="degraded", query=query)

        if self._collection is not None:
            try:
                kwargs = {"query_texts": [query], "n_results": limit}
                if self._embedding is not None:
                    kwargs["query_embeddings"] = [self._embedding.encode(query).tolist()]
                    kwargs.pop("query_texts")
                result = self._collection.query(**kwargs)
                documents = []
                ids = result.get("ids", [[]])[0]
                chunks = result.get("documents", [[]])[0]
                metadatas = result.get("metadatas", [[]])[0]
                distances = result.get("distances", [[]])[0]
                for index, chunk_id in enumerate(ids):
                    metadata = metadatas[index] if index < len(metadatas) else {}
                    document_id = metadata.get("document_id", chunk_id)
                    documents.append(RetrievedDocument(
                        document_id=document_id,
                        title=metadata.get("title", "Untitled"),
                        source_name=metadata.get("source_name", "Unknown source"),
                        source_uri=metadata.get("source_uri") or None,
                        license=metadata.get("license", "verify-before-use"),
                        chunk=chunks[index] if index < len(chunks) else "",
                        score=distances[index] if index < len(distances) else None,
                    ))
                return RetrievalResult(
                    status="available" if documents else "empty",
                    query=query,
                    documents=documents,
                )
            except Exception:
                return RetrievalResult(status="degraded", query=query)

        terms = set(re.findall(r"[a-z0-9]+", query.lower()))
        scored: list[tuple[float, dict]] = []
        for chunks in self.documents.values():
            for item in chunks:
                chunk_terms = set(re.findall(r"[a-z0-9]+", item["chunk"].lower()))
                score = len(terms & chunk_terms) / max(math.sqrt(len(terms) * len(chunk_terms)), 1)
                scored.append((score, item))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        documents = [
            RetrievedDocument(
                document_id=item["document_id"],
                title=item["title"],
                source_name=item["source_name"],
                source_uri=item["source_uri"] or None,
                license=item["license"],
                chunk=item["chunk"],
                score=score,
            )
            for score, item in scored[:limit]
            if score > 0
        ]
        return RetrievalResult(
            status="available" if documents else "empty",
            query=query,
            documents=documents,
        )
