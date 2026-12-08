from typing import Literal

from pydantic import BaseModel, Field


class DocumentIngestRequest(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    content: str = Field(min_length=1, max_length=200000)
    source_name: str = Field(min_length=1, max_length=300)
    source_uri: str | None = Field(default=None, max_length=2000)
    license: str = Field(default="verify-before-use", max_length=200)


class RetrievedDocument(BaseModel):
    document_id: str
    title: str
    source_name: str
    source_uri: str | None = None
    license: str
    chunk: str
    score: float | None = None


class RetrievalResult(BaseModel):
    status: Literal["available", "empty", "degraded"]
    query: str
    documents: list[RetrievedDocument] = Field(default_factory=list)
    disclaimer: str = "Retrieved context is informational; unsupported claims require independent verification."
