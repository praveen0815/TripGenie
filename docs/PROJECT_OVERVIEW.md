# TripGenie Project Overview

## 1. Project Purpose

TripGenie is an AI-assisted travel planning platform that converts a user's constraints and preferences into explainable, editable itineraries. It uses a modular multi-agent workflow for research, itinerary design, verification, and refinement.

TripGenie may generate plans and suggestions, but it must not:

- Fabricate prices, weather, availability, schedules, or booking confirmations.
- Execute bookings or payments.
- Present mock or simulated provider data as live data.
- Allow one authenticated user to access another user's trips or preferences.

## 2. Phase 0 Scope

Phase 0 defines requirements, architecture, data ownership, external integrations, security boundaries, configuration strategy, and implementation sequencing. No application feature is implemented in this phase.

## 3. Functional Requirements

### 3.1 Authentication and Accounts

- Register, authenticate, and deactivate a user account.
- Issue short-lived JWT access tokens and revocable refresh tokens.
- Hash passwords and recovery secrets with Argon2.
- Return user-safe error responses without revealing account state.
- Scope every trip and preference to the authenticated user.

### 3.2 Trip Planning

- Create a trip with destination, origin, dates, party, budget, traveler preferences, and free-text instructions.
- Allow fixed and flexible dates.
- Support one or more destinations.
- Generate a structured day-by-day itinerary.
- Preserve an assumptions and provenance section for every generated plan.
- Allow regeneration for a selected trip segment or complete trip.
- Let users edit, reorder, remove, or add itinerary items.
- Save plan versions and allow restoring a previous version.

### 3.3 Agent Workflow

- Orchestrate a planning workflow instead of invoking a single unconstrained model prompt.
- Include research, itinerary, constraints, verification, and optional itinerary review roles.
- Route tasks through typed state transitions.
- Support Human-in-the-Loop approval before external actions.
- Continue safely when an optional agent or provider is unavailable.

### 3.4 RAG and Knowledge

- Ingest curated, user-approved destination knowledge.
- Store embeddings in a tenant-neutral vector collection with source metadata.
- Return source citations with retrieved content.
- Require freshness or source provenance metadata for time-sensitive information.
- Do not use RAG retrieval as evidence that live availability exists.

### 3.5 Maps, Weather, and Travel Information

- Integrate location search and geocoding.
- Integrate routing and distance data as provider-backed results.
- Integrate weather data for forecast periods and clearly label forecast uncertainty.
- Integrate flights, lodging, activities, and transport data only when credentials and provider terms permit.
- If no provider is configured, return an explicit `not_configured` or `mock` status.
- Never present unavailable live provider results as real facts.

### 3.6 User Controls

- Display the result source, provider, and retrieval time.
- Allow preferences and consent settings to be edited.
- Support trip deletion and data export.
- Require approval for booking or payment actions, which remain out of Phase 1 scope.

### 3.7 System Operations

- Expose health readiness and liveness endpoints.
- Emit structured logs and request/correlation IDs.
- Track latency and provider failures with metrics.
- Support graceful degradation for Redis, RAG, and external providers.
- Store configuration in environment variables or a secrets manager.

## 4. Non-Functional Requirements

| Area | Requirement |
|---|---|
| Availability | Stateless API with independently scalable workers |
| Performance | Record API latency targets per phase; cache stable provider responses |
| Security | TLS in production, secret-free source control, least privilege, JWT rotation |
| Privacy | User data isolation, encrypted transport, sensitive-field minimization |
| Reliability | Idempotency for mutations, retry limits, provider timeouts, workflow recovery |
| Observability | Structured logs, metrics, tracing, provider status, and correlation IDs |
| Accessibility | WCAG 2.1 AA target for user-facing UI |
| Internationalization | Unicode-safe and locale-aware date, currency, and unit presentation |
| Auditability | Store provider provenance and prompt/tool invocation metadata |
| Testing | Unit, integration, end-to-end, and provider contract tests |

## 5. In-Scope MVP

1. Account registration and login.
2. Authenticated trip CRUD.
3. Preference collection.
4. Configurable LLM provider.
5. LangGraph-based itinerary workflow.
6. Structured itinerary versions.
7. ChromaDB RAG retrieval with source metadata.
8. Explicitly labeled mock or simulated provider adapters.
9. Redis caching with local in-memory or disabled fallback.
10. Docker Compose development environment.

## 6. Explicitly Deferred

- Real bookings and payment processing.
- Automatic reservation or purchase.
- Mobile applications.
- Third-party OAuth accounts.
- Live flight or hotel guarantees.
- Dynamic supplier settlement.
- Multi-currency billing.
- Model fine-tuning.
- Enterprise tenancy and regional isolation beyond user-level isolation.

## 7. Success Criteria

Phase 0 is complete when all six design documents exist, implementation boundaries are clear, and each future phase has measurable entry and exit criteria.
