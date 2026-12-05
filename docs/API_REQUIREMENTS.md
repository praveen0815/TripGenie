# TripGenie API Requirements

## 1. API Conventions

- Base path: `/api/v1`.
- JSON request and response bodies.
- RFC 3339 timestamps.
- ISO 8601 dates for trip dates.
- UUID identifiers.
- ISO 4217 currency codes.
- Cursor pagination for collections.
- OpenAPI 3.1 documentation.
- Structured errors:

```json
{
  "error": {
    "code": "trip_not_found",
    "message": "Trip was not found.",
    "correlation_id": "550e8400-e29b-41d4-a716-446655440000"
  }
}
```

## 2. Authentication Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/auth/register` | Create an account |
| POST | `/api/v1/auth/login` | Issue access and refresh tokens |
| POST | `/api/v1/auth/refresh` | Rotate refresh token |
| POST | `/api/v1/auth/logout` | Revoke refresh token |
| GET | `/api/v1/me` | Retrieve current user |
| DELETE | `/api/v1/me` | Request account deletion or disable |

Passwords and tokens are never included in logs or non-auth OpenAPI examples.

## 3. Trip Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/trips` | Create trip |
| GET | `/api/v1/trips` | List owned trips |
| GET | `/api/v1/trips/{trip_id}` | Retrieve trip |
| PATCH | `/api/v1/trips/{trip_id}` | Update trip |
| DELETE | `/api/v1/trips/{trip_id}` | Archive or delete trip |
| GET | `/api/v1/trips/{trip_id}/preferences` | Retrieve preferences |
| PUT | `/api/v1/trips/{trip_id}/preferences` | Replace preferences |

Trip endpoints require object-level ownership checks.

## 4. Itinerary Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/trips/{trip_id}/workflow-runs` | Start planning workflow |
| GET | `/api/v1/workflow-runs/{run_id}` | Retrieve workflow status |
| GET | `/api/v1/trips/{trip_id}/itineraries` | List versions |
| GET | `/api/v1/itineraries/{itinerary_id}` | Retrieve version |
| PATCH | `/api/v1/itineraries/{itinerary_id}` | Edit itinerary |
| POST | `/api/v1/itineraries/{itinerary_id}/restore` | Restore version |
| POST | `/api/v1/itineraries/{itinerary_id}/approve` | Human approval |
| DELETE | `/api/v1/workflow-runs/{run_id}` | Cancel a run |

Workflow creation supports an idempotency key.

## 5. Knowledge and Provider Status Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/providers/status` | Return configured provider status |
| POST | `/api/v1/knowledge/search` | Search authorized knowledge collections |
| GET | `/api/v1/locations/search` | Search maps provider or mock adapter |
| GET | `/api/v1/weather` | Retrieve weather provider or mock adapter data |

Provider responses must include `status`, `provider`, `fetched_at`, and `expires_at`.

## 6. Operations Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health/live` | Process liveness |
| GET | `/health/ready` | Dependency readiness |
| GET | `/metrics` | Prometheus-format metrics |

Health endpoints must not expose credentials or detailed private topology.

## 7. External API Requirements

### Required by MVP Infrastructure

| Integration | Required Status | Notes |
|---|---|---|
| Gemini or OpenAI-compatible LLM | Optional live; mock/default | Provider abstraction mandatory |
| PostgreSQL | Required | System of record |
| Redis | Optional | Cache may be disabled |
| ChromaDB | Optional in early phase | RAG may degrade explicitly |
| Sentence Transformers | Optional | Local or hosted embeddings |

### Travel Provider Integrations

| Integration | Status | Requirement |
|---|---|---|
| Maps/geocoding | Live where configured | Typed normalization and place IDs |
| Weather | Live where configured | Forecast timestamp and uncertainty |
| Routing | Live or mock | Travel-time assumptions |
| Flights | Deferred or mock | No booking or availability guarantee |
| Lodging | Deferred or mock | No booking or availability guarantee |
| Activities | Deferred or mock | No booking or availability guarantee |

Provider names and exact vendors are intentionally not fixed in Phase 0. Product selection should consider terms, coverage, data licensing, and credentials.

## 8. Configuration Variables

See environment variable categories in this table:

| Category | Variables |
|---|---|
| Environment | `APP_ENV`, `LOG_LEVEL`, `CORS_ALLOWED_ORIGINS` |
| Backend | `API_HOST`, `API_PORT`, `PUBLIC_API_URL` |
| Database | `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` |
| Redis | `REDIS_URL`, `REDIS_ENABLED` |
| Security | `JWT_ACCESS_SECRET`, `JWT_REFRESH_SECRET`, `JWT_ACCESS_TTL_SECONDS`, `JWT_REFRESH_TTL_SECONDS`, `ARGON2_*` |
| LLM | `LLM_PROVIDER`, `LLM_API_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, `LLM_TIMEOUT_SECONDS` |
| RAG | `CHROMA_HOST`, `CHROMA_PORT`, `CHROMA_COLLECTION`, `EMBEDDING_MODEL`, `EMBEDDING_DEVICE` |
| Maps | `MAPS_PROVIDER`, `MAPS_API_KEY`, `MAPS_BASE_URL` |
| Weather | `WEATHER_PROVIDER`, `WEATHER_API_KEY`, `WEATHER_BASE_URL` |
| Travel providers | `FLIGHTS_PROVIDER`, `FLIGHTS_API_KEY`, `LODGING_PROVIDER`, `LODGING_API_KEY`, `ACTIVITIES_PROVIDER`, `ACTIVITIES_API_KEY` |

No actual key or credential may be committed. `.env.example` will document placeholders only.

## 9. Error Requirements

| Class | HTTP | Examples |
|---|---|---|
| Validation | 400/422 | Invalid date range, missing destination |
| Authentication | 401 | Missing or expired access token |
| Authorization | 403 | Trip belongs to another user |
| Resource | 404 | Trip or itinerary not found |
| Conflict | 409 | Version conflict or concurrent update |
| Provider | 502/503 | Timeout or provider unavailable |
| Workflow | 422/409 | Invalid state transition or cancellation conflict |
| Internal | 500 | Unexpected server-side failure |

No error response should reveal a provider credential or internal stack trace.

## 10. Validation Requirements

- Reject end dates before start dates.
- Require at least one destination.
- Bound text-field lengths.
- Validate currency and numeric ranges.
- Reject unsupported itinerary item types.
- Normalize provider place IDs; do not trust arbitrary URLs.
- Limit free-text prompt size.
- Reject unknown fields only if API compatibility policy requires it.
