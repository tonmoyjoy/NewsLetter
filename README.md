# AI Newsletter Platform

A production-style, AI-curated newsletter platform that:
- ingests trusted content from RSS / Google News RSS
- deduplicates and ranks articles
- uses Gemini for summaries, insights, subject lines, and embeddings
- clusters related articles with K-Means
- personalizes newsletters by user interests
- sends newsletters and tracks opens/clicks
- supports paid subscriptions via Stripe

## Stack

Backend:
- FastAPI
- SQLAlchemy
- APScheduler
- Gemini API
- Stripe
- Resend (optional, with dry-run fallback)

Frontend:
- Next.js
- React
- TypeScript
- CSS Modules / global CSS

Database:
- SQLite by default for local use
- PostgreSQL when `DATABASE_URL` is set

## Quick start

Run the backend and frontend in **two separate terminals**.

**Terminal 1: Backend**
```powershell
cd backend
..\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

The backend will run on http://127.0.0.1:8000

If you do not already have the project virtual environment, create it once from the repo root:

```powershell
cd "D:\All projects\Ai Newsletter"
python -m venv .venv
```

**Terminal 2: Frontend**
```powershell
cd frontend
npm install
npm run dev
```

The frontend will run on http://localhost:3000

### Optional: set up Stripe / Resend / Gemini

Fill in `backend/.env` from `backend/.env.example` before running the backend if you want live API integrations.

### Docker alternative

If you prefer Docker, run both services with:

```powershell
docker compose up --build
```

This starts the backend on http://127.0.0.1:8000 and serves the frontend through the compose setup.

## Main endpoints

- `GET /health`
- `GET /api/articles`
- `POST /api/ingest/run`
- `POST /api/newsletters/generate`
- `POST /api/newsletters/send/daily`
- `POST /api/newsletters/send/weekly`
- `POST /api/subscribers`
- `POST /api/stripe/create-checkout-session`
- `POST /api/stripe/webhook`
- `GET /t/open/{newsletter_id}/{subscriber_id}.png`
- `GET /t/click`

## Notes

- This repo is designed to be copy-paste runnable on Windows with the repo-root `.venv`.
- If Gemini / Stripe / Resend keys are missing, the app still boots and uses safe fallback behavior.
- Replace sample feeds in `backend/app/core/sources.py` with your preferred trusted sources as needed.
 - `frontend/tsconfig.json` includes `.next/types/**/*.ts` in `include` and `{ name: 'next' }` in `plugins` to support Next.js type generation and editor tooling (these are added automatically by Next.js).
