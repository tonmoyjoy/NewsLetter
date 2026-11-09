# SignalStack: AI-curated newsletter

An automated newsletter business: it ingests trusted news feeds, summarises and ranks them with
Gemini, and emails each reader a personalised issue. Free readers get a **weekly digest** with a
sponsor slot. Paying readers get a **daily premium brief** with analysis and no ads, billed through
**Lemon Squeezy**, which pays out to Bangladeshi bank accounts.

```
RSS feeds ─▶ ingest (dedupe) ─▶ Gemini summary/score ─▶ cluster ─▶ build issue once per edition
                                                                          │
readers ◀── Resend ◀── worker (queue, retries, rate limit) ◀── one delivery per eligible reader
```

| Piece | What it does |
|---|---|
| `backend/` FastAPI | Public API (subscribe, confirm, unsubscribe, preferences), billing, tracking, admin API |
| `backend/app/worker.py` | Sends the email queue (`deliveries` table, `FOR UPDATE SKIP LOCKED`, retries + backoff) |
| `backend/app/scheduler.py` | Ingests every 3 h; builds and sends the premium daily (07:00) and free weekly (Fri 08:00) |
| `frontend/` Next.js 16 | Landing + pricing, confirmation/unsubscribe/preferences pages, `/admin` dashboard |
| `deploy/Caddyfile` | HTTPS, security headers; routes `/api` `/t` `/u` to the API, everything else to the frontend |

## Security model
- **Admin**: one owner account (`ADMIN_EMAIL` + bcrypt hash). The session is an httpOnly, SameSite=Lax JWT cookie; cookie-authenticated writes must come from your own origin (CSRF guard). Every `/api/admin/*` route is checked by a test.
- **Readers**: double opt-in. Signup responses are identical whether or not the email already exists, and an active subscriber can never be modified through signup.
- **Premium** is granted *only* by HMAC-verified, idempotent Lemon Squeezy webhooks.
- **Email links** carry signed tokens. Click tracking redirects only to an article inside that issue, so there's no open redirect. Unsubscribe is RFC 8058 one-click (Gmail/Yahoo bulk-sender requirement), and `GET` links never change state, so link scanners can't unsubscribe people.
- Rate limits on signup, checkout and login, plus a honeypot field against bots.

## Run locally
```bash
# Backend (Python 3.12+)
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
cp .env.example .env
python -m app.cli hash-password                         # paste the line into .env
alembic upgrade head
uvicorn app.main:app --reload                           # http://localhost:8000/docs

# Second terminal: email worker (dry-run logs emails until RESEND_API_KEY is set)
python -m app.worker

# Third terminal: frontend
cd frontend && npm install && npm run dev               # http://localhost:3000 and /admin
```
In `/admin` → **Content** → *Fetch latest news now*, then **Issues** → *Build* → *Preview* → *Test* → *Send*.

Tests: `cd backend && pytest --cov` (123 tests, about 95% coverage; set `TEST_DATABASE_URL` to also run them on Postgres).

## Deploy to a VPS (about 30 minutes)
1. **Server**: any 2 GB Ubuntu VPS (Hetzner, DigitalOcean, Vultr). Install Docker: `curl -fsSL https://get.docker.com | sh`. Open ports 80 and 443.
2. **Code**: `git clone <repo> /opt/signalstack && cd /opt/signalstack && cp .env.example .env`
3. **Secrets**: build the image first with `docker compose build api`, then run
   - `docker compose run --rm --no-deps api python -m app.cli gen-secret` → `SECRET_KEY`
   - `docker compose run --rm --no-deps api python -m app.cli hash-password` → `ADMIN_PASSWORD_HASH` (keep the single quotes)
   - `openssl rand -hex 24` → `POSTGRES_PASSWORD`
   - fill in `COMPANY_ADDRESS` (legally required in every commercial email)
4. **No domain yet?** Set `SITE_ADDRESS=:80`, `PUBLIC_BASE_URL=http://<server-ip>`, `ALLOW_INSECURE_HTTP=true`. This is for testing only: you can't send real email without a domain.
5. `docker compose up -d --build` → open `http://<server-ip>/admin`.
6. **Backups**: `crontab -e` → `15 3 * * * /opt/signalstack/deploy/backup.sh`, and copy `backups/` off the server.

Logs: `docker compose logs -f api worker scheduler` (JSON lines with request IDs). Optional: `SENTRY_DSN`.

## Go-live checklist (to actually earn money)
**1. Domain** (about $10/yr, e.g. Namecheap or Cloudflare). Point an `A` record such as `news.yourdomain.com` at the VPS, set `SITE_ADDRESS`/`PUBLIC_BASE_URL` to it, remove `ALLOW_INSECURE_HTTP`, and run `docker compose up -d`. Caddy fetches HTTPS automatically.

**2. Email: [Resend](https://resend.com)** (has a free tier; check its current limits against your list size)
- Add the domain → paste the SPF/DKIM records Resend gives you into DNS → wait for "Verified".
- Add a DMARC record: `_dmarc` TXT `v=DMARC1; p=none; rua=mailto:you@yourdomain.com`.
- Create an API key → `RESEND_API_KEY`, and set `EMAIL_FROM=SignalStack <newsletter@yourdomain.com>`.
- Send yourself a test from `/admin` and check it lands in the inbox, not spam.

**3. AI: [Gemini API key](https://aistudio.google.com/apikey)** → `GEMINI_API_KEY`. Without it, issues use the feed's own summaries.

**4. Payments: [Lemon Squeezy](https://app.lemonsqueezy.com)** (merchant of record: it collects VAT/sales tax worldwide and pays out to your Bangladeshi bank)
- Create a store, complete identity verification and payout details.
- Products → new **subscription** product, e.g. $5/month → copy the **variant ID** → `LEMONSQUEEZY_VARIANT_ID`. The store ID goes in `LEMONSQUEEZY_STORE_ID`.
- Settings → API → create key → `LEMONSQUEEZY_API_KEY`.
- Settings → Webhooks → URL `https://news.yourdomain.com/api/billing/webhook`, a signing secret of your choice (→ `LEMONSQUEEZY_WEBHOOK_SECRET`), events: all `subscription_*`.
- Use test mode first and buy with a test card; the reader should show as *premium* in `/admin`.

**5. Before announcing**: write a privacy policy page, and send yourself one full week of issues with `AUTO_SEND=false` to review the drafts.

## Revenue levers already built in
- **Premium**: daily brief vs. weekly free, priced via `PREMIUM_PRICE_LABEL`. Every free issue has an upgrade block.
- **Sponsorships**: the free weekly has a sponsor slot after story 3 (`SPONSOR_*`). Until it's sold, it advertises "Advertise in SignalStack" to your `SUPPORT_EMAIL`.
- **Dashboard**: MRR, premium count, growth/churn (30d), open and click rates per issue.

## Configuration
Every setting is listed with comments in [`.env.example`](.env.example). Feeds live in
[`backend/app/core/sources.py`](backend/app/core/sources.py), and editions (what each tier gets) in
[`backend/app/services/editions.py`](backend/app/services/editions.py).

## Schema changes
Edit `backend/app/models.py`, then run `alembic revision --autogenerate -m "describe change"`, review the file, and commit it.
CI fails if models and migrations drift (`alembic check`). Deploys apply migrations automatically (the `migrate` service).
