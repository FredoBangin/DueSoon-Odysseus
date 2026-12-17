# DueSoon on Vercel (private dashboard)

Shape: one Vercel project from this repo, FastAPI as a Python function,
Postgres from the Vercel Marketplace (Neon under the hood), daily Vercel
Cron, owner-login dashboard at `duesoon.fredoo.dev`. Scheduler and ntfy
stay off; reminders are dry-run until delivery is configured.

## How Vercel finds the app

- `pyproject.toml` `[tool.vercel] entrypoint = "src.duesoon.api.app:app"`
  pins DueSoon. Without it the FastAPI preset would auto-detect the
  legacy Odysseus root `app.py`. Do not remove the pin.
- `.vercelignore` keeps the function bundle to `src/duesoon`, `static`,
  `requirements.txt`, and config. Legacy Odysseus code is excluded.
- `.python-version` pins Python 3.12.
- `vercel.json` sets `maxDuration: 300` for the entrypoint and a daily
  cron (`0 12 * * *` UTC) hitting `GET /api/v1/internal/cron`.
  Hobby cron runs once a day, sometime within the scheduled hour.
- Schema creation runs in the FastAPI lifespan (`create_schema`), so the
  first request against a fresh Neon database creates all tables.

## Project setup

1. Import `FredoBangin/DueSoon-Odysseus` as a new Vercel project
   (root directory = repo root, framework preset = FastAPI / Other).
2. Storage tab -> Marketplace -> Neon Postgres -> create and connect to
   the project. This injects `DATABASE_URL` (pooled) and
   `DATABASE_URL_UNPOOLED`. DueSoon accepts plain `DATABASE_URL` and
   normalizes it to the `postgresql+psycopg://` driver automatically.
3. Add the environment variables below (Production; add Preview too if
   previews should boot).
4. Add domain `duesoon.fredoo.dev` to the project, then create the DNS
   record Vercel shows (CNAME) at the DNS host for `fredoo.dev`.
5. Deploy production. Verify `/health/live`, `/health/ready`, `/login`.

## Environment variables

Non-secret:

```text
DUESOON_ENV=production
DUESOON_DRY_RUN=true
DUESOON_SCHEDULER_ENABLED=false
DUESOON_NTFY_ENABLED=false
DUESOON_WEB_ENABLED=true
DUESOON_PUBLIC_ORIGIN=https://duesoon.fredoo.dev
DUESOON_OWNER_USERNAME=<owner username>
DUESOON_TIMEZONE=America/New_York
DUESOON_CANVAS_ENABLED=false
```

Secrets (Vercel env vars only, never in git or chat):

```text
DATABASE_URL                  # injected by Marketplace Neon
DUESOON_API_TOKEN             # long random value; guards API + cron fallback
CRON_SECRET                   # long random value; Vercel sends it as Bearer
DUESOON_OWNER_PASSWORD_HASH   # python -m src.duesoon.auth.passwords hash-stdin
```

Later, to enable Canvas sync (cron then does sync + reminder cycle;
keep `DUESOON_DRY_RUN=true` until ntfy/Discord delivery is verified):

```text
DUESOON_CANVAS_ENABLED=true
DUESOON_CANVAS_BASE_URL=https://<school>.instructure.com
DUESOON_CANVAS_ACCESS_TOKEN=<secret>
```

## Notes / limits

- No in-process scheduler on Vercel: the daily cron is the only
  automatic cycle on Hobby. More frequent polling must call
  `POST /api/v1/internal/cron` with `X-API-Token` from outside, or the
  project moves to a plan with per-minute cron.
- Function filesystem is ephemeral; all state lives in Postgres.
- Login is DueSoon's owner login (secure cookie, CSRF, rate limiting).
  There is no public academic data: API routes require the API token,
  dashboard routes require the browser session.
