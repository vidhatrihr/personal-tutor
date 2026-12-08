End-to-End CI/CD & Multi-Cloud Deployment Guide

This document details the complete production architecture, GitHub CI/CD setup, external services provisioning (Neon, Groq, Cloudflare Workers AI), and deployment configuration for **Backend (Render)** and **Frontend (Cloudflare Workers)** with automated testing on merge to `main`.

---

## Architecture Topology

```
                  +-----------------------------------+
                  |           GitHub Repo             |
                  |  (PRs & Push/Merge to 'main')     |
                  +-----------------+-----------------+
                                    |
                         GitHub Actions CI
                   (Run Backend & Frontend Tests)
                                    |
            +-----------------------+-----------------------+
            | (Tests Pass on 'main')                        |
            v                                               v
+-----------------------+                       +-----------------------+
|   Cloudflare Workers  |                       |     Render (Web)      |
|  (Frontend: Vue 3)    | <--- HTTPS / API ---> |  (Backend: FastAPI)   |
|   Vite + Tailwind     |                       |    Python 3.12/Uvicorn|
+-----------------------+                       +-----------+-----------+
                                                            |
                 +-------------------+----------------------+--------------------+
                 |                   |                                           |
                 v                   v                                           v
       +------------------+ +------------------+                       +------------------+
       |   Neon Postgres  | | Cloudinary Media |                       |  Upstash Redis   |
       |  Serverless DB   | | Documents/Images |                       | Cache / RateLim  |
       | (asyncpg + pool) | | Storage & CDN    |                       | (REST / Redis URI|
       +------------------+ +------------------+                       +------------------+
```

---

## 1. External Services Provisioning & Key Generation

Before configuring deployment platforms, set up the external service accounts and retrieve their connection credentials:

### A. Neon (Serverless PostgreSQL)

1. Go to [Neon Console](https://console.neon.tech/) and create a project (e.g. `personal-tutor`).
2. Neon automatically creates a database `neondb` (or create `tutor`).
3. Under **Connection Details**, ensure **Pooled connection** is toggled ON (crucial for serverless & Render dyno spin-ups):
   - Choose **SQLAlchemy** / **Asyncpg** syntax:
     ```
     postgresql+asyncpg://<user>:<password>@<ep-pooler-id>.neon.tech/<dbname>?sslmode=require
     ```
   - _Note for Alembic_: Alembic sync migrations require the direct (non-pooler) connection:
     ```
     postgresql://<user>:<password>@<ep-direct-id>.neon.tech/<dbname>?sslmode=require
     ```

### B. Cloudinary (Media Storage & Uploads)

1. Sign up / Log in to [Cloudinary Console](https://cloudinary.com/).
2. From the **Dashboard / API Keys**, copy:
   - **Cloud Name**: `CLOUDINARY_CLOUD_NAME`
   - **API Key**: `CLOUDINARY_API_KEY`
   - **API Secret**: `CLOUDINARY_API_SECRET`
   - Or standard **Cloudinary URL**: `cloudinary://<api_key>:<api_secret>@<cloud_name>`

### C. Upstash (Serverless Redis)

1. Go to [Upstash Console](https://console.upstash.com/) and create a Redis database (e.g., `personal-tutor-cache`).
2. Select standard region closest to your Render server (e.g., Frankfurt/Virginia).
3. From the database dashboard, copy:
   - **`UPSTASH_REDIS_REST_URL`**: `https://<endpoint>.upstash.io`
   - **`UPSTASH_REDIS_REST_TOKEN`**: `<token>`
   - **`REDIS_URL`**: `rediss://default:<password>@<endpoint>.upstash.io:6379`

---

## 2. GitHub CI/CD Pipeline Configuration

Create the GitHub Actions workflow file at `.github/workflows/ci-cd.yml` in the root repository.

### Workflow Specification (`.github/workflows/ci-cd.yml`)

```yaml
name: CI/CD Pipeline

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]
  workflow_dispatch:

concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: true

jobs:
  # ==========================================
  # 1. BACKEND TEST & LINT JOB
  # ==========================================
  backend-test:
    name: Backend Tests (Pytest & Ruff)
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: ./backend

    steps:
      - name: Checkout Code
        uses: actions/checkout@v4

      - name: Set up Python 3.12
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'
          cache: 'pip'

      - name: Install Dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt
          pip install pytest pytest-asyncio pytest-cov httpx

      - name: Run Backend Unit & Mastery Tests
        env:
          DATABASE_URL: 'sqlite+aiosqlite:///./test.db'
          JWT_SECRET_KEY: 'test-secret-key-ci-only'
        run: |
          pytest -v tests/

  # ==========================================
  # 2. FRONTEND TEST & BUILD JOB
  # ==========================================
  frontend-test:
    name: Frontend Type-Check & Build
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: ./frontend

    steps:
      - name: Checkout Code
        uses: actions/checkout@v4

      - name: Set up Node.js 20
        uses: actions/setup-node@v4
        with:
          node-version: 20
          cache: 'npm'
          cache-dependency-path: frontend/package-lock.json

      - name: Install Dependencies
        run: npm ci

      - name: TypeScript Validation (vue-tsc)
        run: npm run type-check

      - name: Production Bundle Verification
        run: npm run build
        env:
          VITE_API_URL: 'https://api.placeholder.com'

  # ==========================================
  # 3. AUTOMATED DEPLOY TRIGGER (ON MERGE TO MAIN)
  # ==========================================
  deploy:
    name: Trigger Deployments
    needs: [backend-test, frontend-test]
    if: github.ref == 'refs/heads/main' && github.event_name == 'push'
    runs-on: ubuntu-latest

    steps:
      - name: Notify CI Success
        run: |
          echo "All automated tests passed successfully on main."
          echo "Deploying backend to Render and frontend to Cloudflare Pages..."

      - name: Trigger Render Deploy Hook (Backend)
        if: env.RENDER_DEPLOY_HOOK_URL != ''
        env:
          RENDER_DEPLOY_HOOK_URL: ${{ secrets.RENDER_DEPLOY_HOOK_URL }}
        run: |
          curl -s -X POST "$RENDER_DEPLOY_HOOK_URL"
          echo "Render deployment triggered."
```

---

## 3. Backend Deployment on Render

### A. Create Web Service

1. In the [Render Dashboard](https://dashboard.render.com/), click **New +** -> **Web Service**.
2. Connect your repository: `vidhatrihr/personal-tutor`.
3. Configure the service settings:
   - **Name**: `personal-tutor-backend`
   - **Region**: Oregon (US West) or Frankfurt (EU Central) — _match Neon's region_.
   - **Branch**: `main`
   - **Root Directory**: Leave blank (repository root). The dependency file is at the repository root.
   - **Runtime**: `Python 3`
   - **Build Command**:
     ```bash
     python -m pip install -r requirements.txt && cd backend && python -m alembic --config alembic.ini upgrade head
     ```
   - **Start Command**:
     ```bash
     cd backend && python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT
     ```
   - **Auto-Deploy**: `Yes` (or `No` if triggering exclusively via GitHub Actions Deploy Hook).

### B. Environment Variables on Render

Set these in the Render **Environment** tab. Do not commit credentials to the repository.

| Variable                  | Required               | Value / notes                                                                                                                                  |
| :------------------------ | :--------------------- | :--------------------------------------------------------------------------------------------------------------------------------------------- |
| `DATABASE_URL`            | Yes                    | Neon PostgreSQL connection URL. Standard and `postgresql+psycopg` URLs are normalized to the backend's asyncpg driver.                         |
| `DATABASE_URL_UNPOOLED`   | Recommended for Neon   | Neon direct (unpooled) URL. Alembic migrations use this when provided.                                                                         |
| `JWT_SECRET_KEY`          | Yes                    | A unique, long random secret; do not use the development default.                                                                              |
| `CORS_ORIGINS`            | For browser clients    | Set to `["https://personal-tutor-frontend.vidhatrihr.workers.dev"]` (comma-separated URLs also work). Do not include a path or trailing slash. |
| `CORS_ORIGIN_REGEX`       | Optional               | Defaults to `^https://([a-z0-9-]+-)?personal-tutor-frontend\.vidhatrihr\.workers\.dev$` for production + Workers preview URLs.                 |
| `GROQ_API_KEY`            | For AI tutor/discovery | Groq API key used by `GroqTutorService`.                                                                                                       |
| `GROQ_MODEL`              | Optional               | Defaults to `openai/gpt-oss-20b`.                                                                                                              |
| `CLOUDFLARE_ACCOUNT_ID`   | For chat image upload  | Cloudflare account ID for Workers AI Vision.                                                                                                   |
| `CLOUDFLARE_API_TOKEN`    | For chat image upload  | Cloudflare API token with Workers AI Read/Run permissions.                                                                                     |
| `CLOUDFLARE_VISION_MODEL` | Optional               | Defaults to `@cf/meta/llama-3.2-11b-vision-instruct`.                                                                                          |
| `PYTHON_VERSION`          | Set in Blueprint       | `3.12.0`.                                                                                                                                      |

Cloudinary and Upstash credentials are not currently read by the backend, so they are not needed for this deployment. Add them only when those integrations are implemented.

For an existing Render service, set its Root Directory to the repository root and copy the build and start commands above into the service settings. Adding `render.yaml` does not automatically change an existing manually configured service.

### C. Get Render Deploy Hook URL (For GitHub Actions)

1. On the Render service page, go to **Settings** -> **Deploy Hook**.
2. Copy the URL: `https://api.render.com/deploy/srv-xxxxxx?key=yyyyyy`.
3. In GitHub repo -> **Settings** -> **Secrets and variables** -> **Actions**, add a new secret named `RENDER_DEPLOY_HOOK_URL`.

---

## 4. Frontend Deployment on Cloudflare Workers

### A. Deploy via Cloudflare Workers (Git Integration)

1. In the [Cloudflare Dashboard](https://dash.cloudflare.com/), go to **Workers & Pages** -> **Create** -> **Import a repository**.
2. Select your repository `personal-tutor`.
3. Configure the build settings:
   - **Root directory**: `frontend`
   - **Build command**: `npm run build`
   - **Deploy command**: `npx wrangler deploy` (uses `frontend/wrangler.jsonc`)
4. Set **Environment Variables** (Production & Preview):

| Variable       | Value                                                                            | Description                                                               |
| :------------- | :------------------------------------------------------------------------------- | :------------------------------------------------------------------------ |
| `VITE_API_URL` | Your Render backend base URL, e.g. `https://personal-tutor-backend.onrender.com` | Set to the actual backend URL, without a trailing slash or `/api` suffix. |
| `NODE_VERSION` | `20`                                                                             | Node.js version                                                           |

### B. Single Page Application (SPA) Routing Configuration

For Vue Router HTML5 history mode to work without 404s on page refresh, the repository includes `frontend/wrangler.jsonc` with `"not_found_handling": "single-page-application"` pointing to `./dist`.

---

## 5. Required Files to Add to the Repository

### 1. `frontend/wrangler.jsonc` (For Cloudflare Workers Static Assets & SPA Routing)

```jsonc
{
  "name": "personal-tutor-frontend",
  "compatibility_date": "2026-11-24",
  "assets": {
    "directory": "./dist",
    "not_found_handling": "single-page-application",
  },
}
```

### 2. `.github/workflows/ci-cd.yml` (As detailed in Section 2)

### 3. Backend `render.yaml` (Optional Render Blueprint)

```yaml
services:
  - type: web
    name: personal-tutor-backend
    runtime: python
    buildCommand: python -m pip install -r requirements.txt && cd backend && python -m alembic --config alembic.ini upgrade head
    startCommand: cd backend && python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT
    envVars:
      - key: PYTHON_VERSION
        value: 3.12.0
      - key: DATABASE_URL
        sync: false
      - key: DATABASE_URL_UNPOOLED
        sync: false
      - key: JWT_SECRET_KEY
        generateValue: true
```

---

## 6. End-to-End Verification Flow

1. **Local verification**:
   - `cd backend && pytest tests/`
   - `cd frontend && npm run type-check && npm run build`
2. **Push to feature branch & open PR against `main`**:
   - GitHub Actions runs the CI suite (`backend-test` & `frontend-test`).
   - The deploy stage is skipped on PR.
3. **Merge PR into `main`**:
   - GitHub Actions automatically triggers on push to `main`.
   - Both backend & frontend test suites run.
   - Cloudflare Pages Git integration automatically builds and publishes the configured production branch.
   - Render deploys automatically if Auto-Deploy is enabled; otherwise, a GitHub Actions deploy-hook step must be configured. Adding a GitHub secret alone does not trigger a deployment.
4. **Post-Deploy Health Check**:
   - Visit `https://personal-tutor-frontend.vidhatrihr.workers.dev/login` and refresh the page to verify SPA fallback.
   - Check developer network tab: requests go to `https://<your-render-url>/api/...`.
   - Verify API requests return successfully and CORS allows the deployed frontend origin.

---

## 7. Free-Tier Backend Keep-Alive & Verification

Render's free web service tier spins down after **15 minutes of inactivity**, causing a ~30–60 second cold start on the next frontend request. To prevent cold starts at zero cost:

### A. Why `GET /health` Skips the Database

- `GET /health` returns `{"status": "ok"}` in memory with **no database or external API calls**, responding in milliseconds once warm.
- This keeps Render awake without waking Neon Serverless PostgreSQL (which suspends after 5 minutes of inactivity and counts active compute hours on the free plan).
- Use `GET /health/db` only when you explicitly want to test PostgreSQL connectivity (`{"status": "ok", "db": "ok"}`).

### B. GitHub Actions Scheduled Ping (`.github/workflows/keep-alive.yml`)

The repository includes `.github/workflows/keep-alive.yml`, which runs on a `*/10 * * * *` cron schedule (and `workflow_dispatch` for manual runs):

- Uses `curl` directly on `ubuntu-latest` without checking out the repo (`permissions: {}`, `timeout-minutes: 3`).
- Allows up to 3 attempts with `--connect-timeout 15`, `--max-time 65`, and a 5-second retry delay to ride out cold starts.
- Treats transient cold-start timeouts/`5xx` responses as non-fatal `::warning::` messages so you do not receive noisy failure emails while Render is waking up (only unexpected `4xx` route errors fail the job).

**GitHub Actions caveats to be aware of:**

- **60-day inactivity pause:** GitHub automatically disables `schedule` workflows on repositories with no commits for 60 days. You will need to re-enable the workflow in the **Actions** tab or push a commit if that happens.
- **Schedule jitter:** During peak GitHub Actions load (especially near `:00` and `:30`), cron jobs can be delayed past Render's 15-minute idle timeout.
- **Private repo minutes:** Public repositories get unlimited free Actions minutes. If the repository is ever made private, check your monthly free quota (keep-alive runs ~4,320 times/month; keeping the job checkout-free keeps each run to ~10–15 seconds).

### C. Free External Monitor Setup (Recommended Primary or Backup)

For reliable, maintenance-free 10-minute pings that never pause due to repo inactivity, configure one of these free services pointing to `https://personal-tutor-backend.onrender.com/health`:

1. **cron-job.org (100% Free, custom 10-minute interval):**
   - Sign in at [cron-job.org](https://cron-job.org/) and click **Create cronjob**.
   - **Title:** `Personal Tutor Render Keep-Alive`
   - **URL:** `https://personal-tutor-backend.onrender.com/health`
   - **Execution schedule:** Every `10` minutes (custom cron `*/10 * * * *`).
   - **Request method:** `GET`
   - **Advanced → Request timeout:** `30` seconds (or the maximum allowed on the free plan) so occasional slow wakes do not immediately count as failures.
   - Disable noisy "notify on every single failure" alerts or set failure threshold to 2+ consecutive failures.

2. **UptimeRobot (Free tier, 5-minute interval):**
   - Sign in at [uptimerobot.com](https://uptimerobot.com/) and click **Add New Monitor**.
   - **Monitor Type:** `HTTP(s)`
   - **Friendly Name:** `Personal Tutor Backend`
   - **URL:** `https://personal-tutor-backend.onrender.com/health`
   - **Monitoring Interval:** `5` minutes (default on the free plan).

> **Render free-tier hours note:** Render gives 750 free web service instance hours per month, which covers 1 continuously warm service for a full 31-day month (744 hours). Avoid running multiple always-warm free Render services on the same account if you want to stay within 750 hours/month.

### D. Verifying Render + Cloudflare Behavior After 15+ Minutes Idle

1. **Test the workflow manually:** In GitHub → **Actions** → **Keep-Alive Ping** → **Run workflow**, confirm the step logs `Keep-alive OK (attempt 1/3): HTTP 200 in ...s`.
2. **Wait 15+ minutes with no user traffic**, then check either:
   - Your external monitor history / GitHub Actions **Keep-Alive Ping** logs to confirm periodic `HTTP 200` responses without gaps longer than 15 minutes.
   - Direct curl timing from a terminal:
     ```sh
     curl -i -w "\nTotal time: %{time_total}s\n" https://personal-tutor-backend.onrender.com/health
     ```
     Expected: `HTTP/2 200`, body `{"status":"ok"}`, and total time under ~1–2s (confirming the Render container stayed warm).
3. **Verify Cloudflare Workers frontend end-to-end:**
   - Open `https://personal-tutor-frontend.vidhatrihr.workers.dev` after the 15+ minute idle period.
   - Open browser DevTools → **Network**, navigate or log in, and confirm API requests to `https://personal-tutor-backend.onrender.com/api/...` resolve promptly with `200`/`204` and valid `Access-Control-Allow-Origin` headers rather than hanging for 30–60s on a cold start.
