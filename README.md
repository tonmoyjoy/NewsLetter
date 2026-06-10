# AI Newsletter Platform

AI Newsletter Platform is a FastAPI + Next.js app that:

- ingests trusted content from RSS / Google News RSS
- deduplicates and ranks articles
- uses Gemini for summaries, insights, subject lines, and embeddings
- clusters related articles with K-Means
- personalizes newsletters by user interests
- sends newsletters and tracks opens/clicks
- supports paid subscriptions via Stripe

## What you need

- Windows PowerShell
- Python 3.11+ with `venv`
- Node.js 18+ and npm

## Run it locally

Run the backend and frontend in **two separate terminals**.

If the repo does not already have a virtual environment, create it once from the repo root:

```powershell
cd "D:\All Projects\AI Newsletter"
python -m venv .venv
```

### Terminal 1: Backend

```powershell
cd "D:\All Projects\AI Newsletter\backend"
..\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -m uvicorn app.main:app --reload
```

Backend URL: http://127.0.0.1:8000

If PowerShell blocks script activation, run this once in the same terminal before activating:

```powershell
Set-ExecutionPolicy -Scope Process RemoteSigned
```

### Terminal 2: Frontend

```powershell
cd "D:\All Projects\AI Newsletter\frontend"
npm install
npm run dev
```

Frontend URL: http://localhost:3000

## Open the app

1. Start the backend.
2. Start the frontend.
3. Open http://localhost:3000.
4. Click **Bootstrap pipeline** to load sample content into the dashboard.

## Connection details

- The frontend reads the backend URL from `NEXT_PUBLIC_API_BASE`.
- By default, it points to `http://localhost:8000`.
- Backend CORS already allows `http://localhost:3000` and `http://127.0.0.1:3000`.

## Optional configuration

Fill in `backend/.env` from `backend/.env.example` if you want live Gemini, Stripe, or Resend integrations.

The app still boots without those keys and uses safe fallback behavior.

## Docker alternative

If you prefer Docker, run:

```powershell
docker compose up --build
```

This starts the backend on http://127.0.0.1:8000 and the frontend through the compose setup.

## Useful endpoints

- `GET /health`
- `GET /api/articles`
- `GET /api/analytics/summary`
- `POST /api/bootstrap`
- `POST /api/subscribers`
- `POST /api/newsletters/send/daily`
- `POST /api/stripe/create-checkout-session`
- `GET /t/open/{newsletter_id}.png`
- `GET /t/click`

## Notes

- The backend uses SQLite by default for local use.
- PostgreSQL is used when `DATABASE_URL` is set.
- If the dashboard looks empty, run the backend first and then click **Bootstrap pipeline**.
