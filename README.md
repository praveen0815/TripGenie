# TripGenie

TripGenie is an AI-assisted travel planning platform. Phase 1 provides only the project foundation; AI agents, live travel providers, and bookings are not implemented.

## Prerequisites

- Node.js 22 or newer
- npm
- Python 3.12 or newer

## Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

Copy `frontend/.env.example` to `frontend/.env` for custom API configuration.

Build the frontend:

```powershell
cd frontend
npm run build
```

## Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open:

- API documentation: `http://127.0.0.1:8000/docs`
- Liveness: `http://127.0.0.1:8000/health/live`
- Readiness: `http://127.0.0.1:8000/health/ready`
- Versioned liveness: `http://127.0.0.1:8000/api/v1/health/live`

Copy `backend/.env.example` to `backend/.env` for local overrides.

Configure `DATABASE_URL` for PostgreSQL and set both JWT secret variables to independent random values of at least 32 characters.

Create or update database migrations:

```powershell
cd backend
.venv\Scripts\Activate.ps1
alembic upgrade head
```

Authentication endpoints are available under `/api/v1/auth`:

- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/refresh`
- `POST /api/v1/auth/logout`
- `GET /api/v1/me`
- `PATCH /api/v1/me`

Phase 3 trip and itinerary endpoints are available under `/api/v1/trips` and `/api/v1/itineraries`.

Phase 4 planning endpoints are available under `/api/v1/planning`:

- `POST /api/v1/planning/understand`
- `POST /api/v1/planning/draft`
- `GET /api/v1/planning/providers/status`

Planning defaults to the mock provider. Configure `LLM_PROVIDER`, `LLM_API_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, and `LLM_TIMEOUT_SECONDS` for Gemini or an OpenAI-compatible provider. Mock and live provider behavior must remain explicitly distinguishable.

External tool integration endpoints are available under `/api/v1/tools`; set `EXTERNAL_PROVIDER_MODE=live` only when live credentials and provider URLs are configured.

Destination research is available at `POST /api/v1/research/destination`.

Deterministic travel budget estimates are available at `POST /api/v1/budget/estimate`. Results are planning estimates, never confirmed prices.

Itinerary, accommodation, central orchestration, and RAG endpoints are available under `/api/v1/agents`, `/api/v1/planning/coordinate`, and `/api/v1/rag`.

Run backend tests:

```powershell
cd backend
.venv\Scripts\Activate.ps1
pytest
```

## Configuration

The root `.env.example` lists the planned platform variables. The backend and frontend use their own example files in Phase 1.

Never commit real API keys or credentials. Mock and live provider behavior must remain explicitly distinguishable in later phases.
