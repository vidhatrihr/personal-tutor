End-to-End CI/CD & Multi-Cloud Deployment Guide

This document details the complete production architecture, GitHub CI/CD setup, external services provisioning (Neon, Cloudinary, Upstash), and deployment configuration for **Backend (Render)** and **Frontend (Cloudflare Pages)** with automated testing on merge to `main`.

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
|   Cloudflare Pages    |                       |     Render (Web)      |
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
   - **Root Directory**: `backend`
   - **Runtime**: `Python 3` (or `Docker` using `backend/Dockerfile`)
   - **Build Command**:
     ```bash
     pip install -r requirements.txt && alembic upgrade head
     ```
   - **Start Command**:
     ```bash
     uvicorn app.main:app --host 0.0.0.0 --port $PORT
     ```
   - **Auto-Deploy**: `Yes` (or `No` if triggering exclusively via GitHub Actions Deploy Hook).

### B. Environment Variables on Render

Add the following in the **Environment** tab:

| Variable                      | Recommended Value / Format                                                          | Purpose                        |
| :---------------------------- | :---------------------------------------------------------------------------------- | :----------------------------- |
| `DATABASE_URL`                | `postgresql+asyncpg://<user>:<password>@<ep-pooler>.neon.tech/<db>?sslmode=require` | Asyncpg runtime connection     |
| `DIRECT_DATABASE_URL`         | `postgresql://<user>:<password>@<ep-direct>.neon.tech/<db>?sslmode=require`         | Alembic synchronous migrations |
| `JWT_SECRET_KEY`              | Generate via `openssl rand -hex 32`                                                 | Token security                 |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `10080` (7 days)                                                                    | Session duration               |
| `CORS_ORIGINS`                | `["https://<your-cloudflare-subdomain>.pages.dev", "https://yourcustomdomain.com"]` | Allow frontend requests        |
| `CLOUDINARY_CLOUD_NAME`       | `<your-cloud-name>`                                                                 | Media uploads                  |
| `CLOUDINARY_API_KEY`          | `<your-api-key>`                                                                    | Media authentication           |
| `CLOUDINARY_API_SECRET`       | `<your-api-secret>`                                                                 | Media secret                   |
| `UPSTASH_REDIS_REST_URL`      | `https://<endpoint>.upstash.io`                                                     | Upstash REST API               |
| `UPSTASH_REDIS_REST_TOKEN`    | `<token>`                                                                           | Upstash Token                  |
| `REDIS_URL`                   | `rediss://default:<password>@<endpoint>.upstash.io:6379`                            | Native Redis protocol          |
| `LLM_PROVIDER`                | `openai` or `gemini` or `anthropic`                                                 | LLM service                    |
| `LLM_API_KEY`                 | `<your-llm-api-key>`                                                                | AI generation                  |
| `EMBEDDING_MODEL`             | `text-embedding-3-small`                                                            | Vector embeddings              |
| `PYTHON_VERSION`              | `3.12.0`                                                                            | Python runtime pin             |

### C. Get Render Deploy Hook URL (For GitHub Actions)

1. On the Render service page, go to **Settings** -> **Deploy Hook**.
2. Copy the URL: `https://api.render.com/deploy/srv-xxxxxx?key=yyyyyy`.
3. In GitHub repo -> **Settings** -> **Secrets and variables** -> **Actions**, add a new secret named `RENDER_DEPLOY_HOOK_URL`.

---

## 4. Frontend Deployment on Cloudflare Pages

### A. Deploy via Cloudflare Pages (Git Integration)

1. In the [Cloudflare Dashboard](https://dash.cloudflare.com/), go to **Workers & Pages** -> **Create application** -> **Pages** -> **Connect to Git**.
2. Select your repository `personal-tutor`.
3. Configure the build settings:
   - **Framework preset**: `Vite`
   - **Root directory**: `frontend`
   - **Build command**: `npm run build`
   - **Build output directory**: `dist`
4. Set **Environment Variables** (Production & Preview):

| Variable       | Value                                         | Description                  |
| :------------- | :-------------------------------------------- | :--------------------------- |
| `VITE_API_URL` | `https://personal-tutor-backend.onrender.com` | Live Render backend endpoint |
| `NODE_VERSION` | `20`                                          | Node.js version              |

### B. Single Page Application (SPA) Routing Configuration

For Vue Router HTML5 history mode to work without 404s on page refresh, add a `_redirects` file in `frontend/public/_redirects`:

```
/*    /index.html   200
```

---

## 5. Required Files to Add to the Repository

### 1. `frontend/public/_redirects` (For Cloudflare Pages SPA Routing)

```
/*    /index.html   200
```

### 2. `.github/workflows/ci-cd.yml` (As detailed in Section 2)

### 3. Backend `render.yaml` (Optional Render Blueprint)

```yaml
services:
  - type: web
    name: personal-tutor-backend
    runtime: python
    rootDir: backend
    buildCommand: pip install -r requirements.txt && alembic upgrade head
    startCommand: uvicorn app.main:app --host 0.0.0.0 --port $PORT
    envVars:
      - key: PYTHON_VERSION
        value: 3.12.0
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
   - Upon green status:
     - The Render Deploy Hook triggers backend deployment and runs DB migrations.
     - Cloudflare Pages automatically detects the merge to `main`, pulls changes, injects `VITE_API_URL`, and publishes the frontend.
4. **Post-Deploy Health Check**:
   - Visit `https://<your-cloudflare-subdomain>.pages.dev/login`.
   - Check developer network tab: requests go to `https://<your-render-url>/api/...`.
   - Verify CORS headers return correctly.
