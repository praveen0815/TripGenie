# TripGenie Database Design

## 1. Database Strategy

PostgreSQL is the system of record. SQLAlchemy defines typed models and Alembic manages migrations. Redis is cache and ephemeral coordination, not a source of truth. ChromaDB stores retrievable embeddings and source metadata, not relational travel truth.

## 2. Core Entities

### User

| Field | Type | Constraints |
|---|---|---|
| id | UUID | primary key |
| email | CITEXT or normalized string | unique, indexed |
| password_hash | text | Argon2 encoded |
| display_name | varchar(100) | nullable |
| status | enum | active, disabled |
| created_at | timestamptz | required |
| updated_at | timestamptz | required |
| last_login_at | timestamptz | nullable |

### RefreshToken

| Field | Type | Constraints |
|---|---|---|
| id | UUID | primary key |
| user_id | UUID | foreign key, indexed |
| token_hash | text | unique |
| expires_at | timestamptz | required |
| revoked_at | timestamptz | nullable |
| created_at | timestamptz | required |

Refresh tokens must be stored only as hashes.

### Trip

| Field | Type | Constraints |
|---|---|---|
| id | UUID | primary key |
| user_id | UUID | foreign key, indexed |
| title | varchar(200) | required |
| origin | JSON or normalized location reference | required or nullable |
| destinations | JSON or normalized location relation | required |
| start_date | date | nullable for flexible trips |
| end_date | date | nullable |
| flexible_dates | boolean | required |
| travelers | integer | greater than zero |
| budget_amount | numeric | nullable |
| budget_currency | char(3) | nullable |
| status | enum | draft, planning, ready, archived |
| created_at | timestamptz | required |
| updated_at | timestamptz | required |

### TripPreference

| Field | Type | Constraints |
|---|---|---|
| id | UUID | primary key |
| trip_id | UUID | foreign key, unique per trip/key |
| key | varchar(100) | required |
| value | JSONB | required |
| source | enum | user, inferred, default |
| updated_at | timestamptz | required |

### Itinerary

| Field | Type | Constraints |
|---|---|---|
| id | UUID | primary key |
| trip_id | UUID | foreign key, indexed |
| version_number | integer | unique with trip_id |
| title | varchar(200) | required |
| status | enum | draft, generated, edited, approved |
| content | JSONB | required |
| assumptions | JSONB | required |
| model_name | varchar(100) | nullable |
| prompt_version | varchar(100) | required |
| created_at | timestamptz | required |
| created_by | enum | user, agent |

### ItineraryItem

For initial normalization, itinerary items are JSONB inside `Itinerary`. A normalized item entity may be introduced if editing or filtering requires:

- Stable item IDs.
- Relational day and sequence indexes.
- Independent provider results.
- Conflict and constraint queries.

If normalized:

| Field | Type | Constraints |
|---|---|---|
| id | UUID | primary key |
| itinerary_id | UUID | foreign key, indexed |
| day_number | integer | positive |
| sequence_number | integer | non-negative |
| item_type | enum | transport, lodging, activity, meal, free_time |
| title | varchar(200) | required |
| location_ref | JSONB or location foreign key | nullable |
| start_at | timestamptz | nullable |
| end_at | timestamptz | nullable |
| data | JSONB | required |

### WorkflowRun

| Field | Type | Constraints |
|---|---|---|
| id | UUID | primary key |
| trip_id | UUID | foreign key, indexed |
| itinerary_id | UUID | nullable |
| status | enum | queued, running, awaiting_approval, succeeded, failed, cancelled |
| graph_name | varchar(100) | required |
| graph_version | varchar(100) | required |
| input_snapshot | JSONB | required |
| state_snapshot | JSONB | no secrets |
| error_code | varchar(100) | nullable |
| started_at | timestamptz | nullable |
| completed_at | timestamptz | nullable |
| created_at | timestamptz | required |

### AgentStep

| Field | Type | Constraints |
|---|---|---|
| id | UUID | primary key |
| workflow_run_id | UUID | foreign key, indexed |
| step_name | varchar(100) | required |
| step_status | enum | pending, running, succeeded, failed, skipped |
| input_summary | JSONB | secret-safe |
| output_summary | JSONB | secret-safe |
| started_at | timestamptz | required |
| completed_at | timestamptz | nullable |
| duration_ms | integer | nullable |
| provider | varchar(100) | nullable |
| provider_request_id | varchar(200) | nullable |

### Location

| Field | Type | Constraints |
|---|---|---|
| id | UUID | primary key |
| provider | varchar(100) | required |
| provider_place_id | varchar(200) | required |
| name | varchar(200) | required |
| latitude | numeric(9,6) | nullable |
| longitude | numeric(9,6) | nullable |
| address | text | nullable |
| metadata | JSONB | provider-normalized |

Unique constraint: (`provider`, `provider_place_id`).

### KnowledgeDocument

| Field | Type | Constraints |
|---|---|---|
| id | UUID | primary key |
| source_name | varchar(200) | required |
| source_uri | text | required |
| title | varchar(300) | required |
| content_hash | char(64) | unique |
| published_at | timestamptz | nullable |
| retrieved_at | timestamptz | required |
| license | varchar(100) | required |
| status | enum | active, superseded, removed |

### ProviderResult

| Field | Type | Constraints |
|---|---|---|
| id | UUID | primary key |
| trip_id | UUID | foreign key, nullable |
| itinerary_id | UUID | foreign key, nullable |
| provider | varchar(100) | required |
| provider_type | enum | maps, weather, flights, lodging, activities |
| request_hash | char(64) | required |
| status | enum | live, mock, unavailable, not_configured |
| result | JSONB | normalized and untrusted |
| fetched_at | timestamptz | required |
| expires_at | timestamptz | required |

Provider result caching must never transform `mock` into `live`.

### AuditEvent

| Field | Type | Constraints |
|---|---|---|
| id | UUID | primary key |
| user_id | UUID | nullable |
| actor_type | enum | user, agent, system |
| action | varchar(100) | required |
| resource_type | varchar(100) | required |
| resource_id | UUID | nullable |
| metadata | JSONB | secret-safe |
| correlation_id | uuid | indexed |
| created_at | timestamptz | required |

## 3. Relationships

- User 1:N Trip.
- Trip 1:N TripPreference.
- Trip 1:N Itinerary.
- Itinerary 1:N ItineraryItem only after normalization.
- Trip 1:N WorkflowRun.
- WorkflowRun 1:N AgentStep.
- Itinerary 1:N ProviderResult.
- KnowledgeDocument 1:N chunks stored in ChromaDB; PostgreSQL is the source record.
- RefreshToken N:1 User.

## 4. Isolation and Integrity

- Every query for user-owned resources includes `user_id`.
- PostgreSQL foreign keys enforce ownership graph integrity.
- Row-level security may be added in a later phase if it adds defense in depth.
- JSONB schemas are validated by Pydantic before storage.
- Currency values use `numeric` and ISO currency codes.
- Soft deletes are used for trips and content that require auditability.
- Cascades are limited to explicitly owned child records.

## 5. Indexing

- `trip(user_id, updated_at)`.
- `itinerary(trip_id, version_number)` unique.
- `workflow_run(trip_id, created_at)`.
- `agent_step(workflow_run_id, started_at)`.
- `provider_result(request_hash, fetched_at)`.
- `audit_event(correlation_id, created_at)`.
- `refresh_token(user_id, expires_at)`.

## 6. Migration Policy

- Every schema change is a backward-compatible Alembic revision where practical.
- Destructive migrations require an operational plan and backup.
- Index creation in production is batched or uses concurrent migration support.
- JSONB fields have Pydantic validation and stable versioned schemas.
