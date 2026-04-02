# Meta Ads Reporting System (Production-Lean)

A practical Meta Ads reporting system for performance media buyers with:
- FastAPI backend (all secrets kept server-side)
- PostgreSQL storage
- Incremental Meta Insights sync (default: yesterday)
- EGP-only normalized reporting
- Backend creative analysis + optional AI refinement
- Lightweight dashboard using backend APIs (no mock data)

## Architecture

### Backend modules
- `meta_client`: Meta Marketing API / Insights API client with pagination + retry.
- `sync_service`: Incremental sync orchestrator across multiple ad accounts.
- `normalizer`: Maps raw insights into daily normalized metrics and EGP conversion.
- `fx_service`: Retrieves and caches FX rates into PostgreSQL.
- `storage`: DB read/write and upsert logic.
- `analysis_engine`: Creative classification + diagnosis + structured analysis output.
- `api`: FastAPI routes used by the dashboard.

### Database tables
- `raw_meta_insights`
- `normalized_performance_daily`
- `creative_performance_daily`
- `sync_runs`
- `fx_rates`

## Setup

1. Install dependencies:
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
```

2. Copy and edit env vars:
```bash
cp .env.example .env
```

3. Ensure PostgreSQL is running and `DATABASE_URL` points to your DB.

4. Run the app:
```bash
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

5. Open dashboard:
- `http://localhost:8000`

## API overview
- `POST /api/sync` trigger sync (defaults to yesterday)
- `GET /api/accounts`
- `GET /api/sync-status`
- `GET /api/dashboard`
- `GET /api/analysis`

## Notes
- All Meta API calls happen on backend only.
- All AI calls happen on backend only.
- Currency in dashboard and KPI logic is EGP only.
- Sync is incremental using `sync_runs` watermarking.
