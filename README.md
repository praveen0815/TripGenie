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

Run backend tests:

```powershell
cd backend
.venv\Scripts\Activate.ps1
pytest
```

## Configuration

The root `.env.example` lists the planned platform variables. The backend and frontend use their own example files in Phase 1.

Never commit real API keys or credentials. Mock and live provider behavior must remain explicitly distinguishable in later phases.
