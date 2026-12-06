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
