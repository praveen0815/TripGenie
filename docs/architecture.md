# TripGenie System Architecture

## 1. Architecture Summary

TripGenie uses a modular monolith for the initial API and a separately scalable worker boundary for asynchronous agent workflows. The frontend communicates only through versioned REST endpoints. The API coordinates authentication, persistence, caching, RAG, provider adapters, and workflow execution.

```mermaid
flowchart LR
    Web[React + TypeScript SPA] -->|HTTPS /api/v1| API[FastAPI API]
    API --> PG[(PostgreSQL)]
    API --> Redis[(Redis)]
    API --> RAG[(ChromaDB)]
    API --> WF[LangGraph Workflow]
    WF --> LLM[LLM Provider Adapter]
    WF --> Tools[Travel Tool Adapters]
    Tools --> Maps[Maps Provider]
    Tools --> Weather[Weather Provider]
    Tools --> Travel[Flights / Hotels / Activities]
```

## 2. Frontend Architecture

### Technology

- React, TypeScript, Vite, and Tailwind CSS.
- React Router for navigation.
- A typed API client generated or maintained alongside the OpenAPI contract.
- A server-state library may be introduced only if it provides a clear benefit.
- Feature modules aligned to domain boundaries.

### Proposed Structure

```text
frontend/
  src/
    app/
    features/
      auth/
      trips/
      itinerary/
      preferences/
    components/
    lib/
      api/
      auth/
      formatters/
    pages/
    test/
```

### Frontend Responsibilities

- Collect and validate user input.
- Maintain session state and refresh access tokens.
- Render provenance and provider status.
- Prevent presentation of mock data as live.
- Provide edit, compare, and restore interactions for itinerary versions.
- Display workflow progress and recoverable failures.

## 3. Backend Architecture

### Technology

- Python, FastAPI, Pydantic v2, SQLAlchemy 2, and Alembic.
- LangChain and LangGraph for provider and agent orchestration.
- ChromaDB and Sentence Transformers for RAG.
- PostgreSQL and Redis.
- Pytest for unit and integration testing.

### Proposed Structure

```text
backend/
  app/
    api/
      v1/
        routes/
        schemas/
        dependencies/
    core/
      config.py
      logging.py
      security.py
      errors.py
    domain/
      auth/
      trips/
      itineraries/
      preferences/
      knowledge/
    infrastructure/
      database/
      cache/
      rag/
      llm/
      providers/
      jobs/
    agents/
      graphs/
      nodes/
      state.py
      prompts/
    main.py
  alembic/
  tests/
```

### Dependency Direction

- Routes depend on application services.
- Application services depend on interfaces, not concrete providers.
- Infrastructure implements interfaces.
- Domain logic must not import FastAPI or SQLAlchemy types.
- Agent state and tools use Pydantic models.

## 4. API Architecture

- Versioned REST API under `/api/v1`.
- Pydantic request and response models.
- Central exception mapping for validation, authorization, provider, and workflow errors.
- Request ID middleware and structured logs.
- Idempotency keys for create operations that may be retried.
- Cursor or keyset pagination for trip and itinerary collections.
- OpenAPI as a generated contract.

## 5. Agent Architecture

See [AGENT_ARCHITECTURE.md](./AGENT_ARCHITECTURE.md).

## 6. External Data Boundaries

External providers are behind typed adapters with:

- Provider name and version.
- Timeout and retry policy.
- Circuit and cache behavior.
- Result freshness timestamp.
- Provenance metadata.
- Explicit mock or live status.

Provider-specific schema is normalized before crossing domain boundaries.

## 7. Deployment Architecture

```text
Browser
  -> Reverse Proxy / API Gateway
  -> React static files
  -> FastAPI replicas
       -> PostgreSQL primary
       -> Redis
       -> ChromaDB
       -> External providers
```

Development uses Docker Compose. Production may replace process boundaries with containers but should preserve:

- A stateless API.
- Persistent PostgreSQL storage.
- Redis or managed equivalent.
- Durable agent job storage or event correlation.
- Centralized logs and metrics.

## 8. Security Boundaries

- Authentication occurs before route authorization.
- Object authorization is performed against `user_id`.
- Secrets are injected only at runtime.
- CORS allowlists exact origins.
- CSV, HTML, prompt, and URL fields are validated and escaped appropriately.
- External provider responses are untrusted and normalized.
- Generated content cannot directly issue side-effecting tool calls.
- Destructive operations require confirmed intent and are audited.

## 9. Scalability Design

- Horizontal API scaling with no server-local state.
- Redis caching for stable provider and metadata reads.
- Worker concurrency limits for LLM calls.
- Database indexes and connection pooling.
- Optional task queue after a Phase 2+ load requirement.
- RAG collection partitioning or namespace strategy before large ingestion.
- Provider quotas and backoff are enforced centrally.
