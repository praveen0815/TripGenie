# TripGenie Development Roadmap

## Phase 0: Technical Foundation

**Status:** Complete after this document set is reviewed.

**Entry criteria**

- A project objective has been approved.
- No existing application features require preservation.

**Exit criteria**

- Scope and functional requirements documented.
- System and data architectures approved.
- Agent, API, external integration, security, and folder boundaries defined.
- Future phases have dependencies and validation gates.

**Deliverables**

- `PROJECT_OVERVIEW.md`
- `architecture.md`
- `DATABASE_DESIGN.md`
- `AGENT_ARCHITECTURE.md`
- `API_REQUIREMENTS.md`
- `DEVELOPMENT_ROADMAP.md`

**Wait for approval before starting Phase 1.**

## Phase 1: Project Scaffold and Platform Skeleton

**Planned work**

- Create backend and frontend folders.
- Configure FastAPI, Pydantic, SQLAlchemy, and Alembic.
- Configure React, TypeScript, Vite, and Tailwind.
- Add Docker and Docker Compose development services.
- Add environment templates and configuration validation.
- Add health, live, ready, and metrics foundations.
- Establish test runners and CI placeholders.

**Major tests**

- Backend configuration and health tests.
- Frontend build and smoke test.
- Docker Compose startup validation.
- Pytest and Vitest installation verification.

**Exit gate**

- Application starts locally.
- `/health/live` and `/health/ready` return the documented shape.
- The frontend builds and opens.
- No secrets are committed.

## Phase 2: Authentication and User Isolation

**Planned work**

- Implement User and RefreshToken models.
- Implement Argon2 hashing.
- Implement access and refresh JWT lifecycle.
- Add auth dependencies and ownership guards.
- Implement account and logout endpoints.
- Add security headers and CORS policy.

**Major tests**

- Registration and login.
- Invalid credentials.
- Access expiry and refresh rotation.
- Cross-user resource rejection.
- Revoked-token handling.

**Exit gate**

- Every owned resource has an isolation test.
- Refresh and access credentials are never logged.
- Alembic migrations are reversible where practical.

## Phase 3: Trip and Preference Domain

**Planned work**

- Implement Trip, TripPreference, Location, and AuditEvent entities.
- Implement trip CRUD and preference endpoints.
- Add Pydantic validation and cursor pagination.
- Implement soft deletion and audit events.

**Major tests**

- Trip validation and ownership.
- Preference update behavior.
- Pagination.
- Audit records.
- Cross-user denial.

**Exit gate**

- Trip CRUD passes integration tests.
- User isolation is verified in every endpoint.

## Phase 4: LLM Provider and Structured Agent Foundation

**Planned work**

- Implement provider abstraction.
- Implement mock and configurable Gemini/OpenAI-compatible adapters.
- Implement Pydantic state and structured outputs.
- Implement LangGraph phases for normalize, plan, constrain, and verify.
- Persist workflow runs and agent steps.

**Major tests**

- Provider fallback and timeout.
- Structured output validation.
- State transitions and replay-safe failure.
- Tool-call budget and cancellation.

**Exit gate**

- A mock-provider workflow produces a complete structured draft.
- Real provider opt-in works only with configured credentials.
- No booking or payment tool exists.

## Phase 5: RAG and Curated Knowledge

**Planned work**

- Add embedding and ChromaDB infrastructure.
- Implement document ingestion contracts.
- Add content hashing and source metadata.
- Implement retrieval provenance.
- Add freshness and license fields.

**Major tests**

- Deterministic retrieval tests.
- Source and license metadata.
- Duplicate ingestion.
- RAG unavailable behavior.
- Mock versus live data separation.

**Exit gate**

- Retrieved responses include source citations.
- ChromaDB degradation is explicit.

## Phase 6: Itinerary Versions and Editing

**Planned work**

- Implement itinerary persistence and versioning.
- Implement item edit and restore operations.
- Add approval and regeneration states.
- Add conflict and constraint checks.
- Implement provider provenance in itinerary results.

**Major tests**

- Sequential version numbering.
- Restore behavior.
- Concurrent edit conflict.
- Provenance-preserving updates.
- Cross-user denial.

**Exit gate**

- Every saved workflow output has provenance and assumptions.
- Users can edit, regenerate, and restore plans.

## Phase 7: External Travel Provider Adapters

**Planned work**

- Implement maps, geocoding, weather, routing, and optional travel providers.
- Add Redis caching with TTL.
- Normalize provider status and timestamps.
- Add retries, deadlines, and circuit behavior.
- Clearly separate live and mock providers in API responses.

**Major tests**

- Contract tests for each adapter.
- Timeout and retry behavior.
- Cache lifecycle.
- Mock-versus-live labeling.
- Missing credential behavior.

**Exit gate**

- Live integrations work only with credentials.
- All missing/failed providers degrade safely.
- No fabricated availability or prices.

## Phase 8: Frontend

**Planned work**

- Implement auth, trip, preference, workflow, and itinerary screens.
- Add provenance and provider-status presentation.
- Add loading, empty, error, and degraded states.
- Add itinerary editing and version comparison.
- Add Vitest unit tests and Playwright flows.

**Major tests**

- Account and trip journeys.
- Cross-user and unauthorized UI behavior.
- Workflow and regeneration flow.
- Editing and restoring a version.
- Accessibility and responsive smoke checks.

**Exit gate**

- Core E2E flow passes in an isolated test environment.
- Mock and live results are visually distinguishable.
- UI states are accessible and localized enough for MVP.

## Phase 9: Production Readiness

**Planned work**

- Add CI/CD pipeline.
- Optimize Docker images and add non-root execution.
- Add deployment manifests.
- Add backups and migration runbooks.
- Complete telemetry, rate limiting, and alerting.
- Add load testing and disaster recovery documentation.
- Security review and dependency audit.

**Major tests**

- Container startup and restart.
- Migration upgrade and rollback.
- Load and soak tests.
- Failure injection.
- Security authorization matrix.

**Exit gate**

- Documented deployment and rollback.
- No critical dependency or authorization findings.
- Readiness and metrics are operational.

## Cross-Phase Quality Gates

Each phase requires:

1. Documented behavior.
2. Focused tests actually executed.
3. Migration safety for data changes.
4. Security and user-isolation review.
5. Mock/live provider labeling review.
6. Phase completion report.
7. Explicit approval before the next phase.
