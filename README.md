# Personal Tutor

> **An adaptive AI tutor that finds where a learner is stuck, scaffolds understanding through progressive Socratic hints, and tracks real concept mastery—not busywork.**

[![CI Pipeline](https://github.com/vidhatrihr/personal-tutor/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/vidhatrihr/personal-tutor/actions/workflows/ci-cd.yml)
[![Homingo Hackathon C3](https://img.shields.io/badge/Homingo%20Hackathon-Problem%20C3-536c50)](https://hackathon.homingo.co.in/problem-statements#c3)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI%20%7C%20Python%203.12-009688)](https://fastapi.tiangolo.com/)
[![Vue 3](https://img.shields.io/badge/Frontend-Vue%203%20%7C%20TypeScript-42b883)](https://vuejs.org/)

Built for the **[Homingo Hackathon (Edition 01) — Problem Statement C3: "A tutor for every learner"](https://hackathon.homingo.co.in/problem-statements#c3)** (_LLM Apps_ track):

> _"The best way to learn has always been a great personal tutor, and almost nobody has one. An AI tutor can find exactly where a learner is stuck, explain it in their language and at their level, and keep going until they understand. We want learning apps that prove people actually learned, not apps that only keep them busy."_

---

## Visual Demo & Overview

- **Live Frontend:** <https://personal-tutor-frontend.vidhatrihr.workers.dev>
- **Local API Docs (Swagger UI):** `http://localhost:8000/docs`
- **Health Checks:** `http://localhost:8000/health` (lightweight liveness) and `http://localhost:8000/health/db` (verifies PostgreSQL connectivity)

### Architecture & Adaptive Learning Loop

```mermaid
flowchart LR
    Learner["Learner (Vue 3 SPA)"] -->|JWT Auth & Requests| API["FastAPI Backend (/api)"]

    subgraph Intelligence["Adaptive Tutoring & Mastery Engine"]
        Context["Learner Context\n(Profile, Mastery, Misconceptions, Observations)"]
        Prompt["6 Teaching Strategies &\n5-Level Hint Ladder (0-4)"]
        Verify["Deterministic Checks\n(AST Math & Map Haversine)"]
        Mastery["EMA Mastery + Spaced Repetition\n& Prerequisite Root-Cause Engine"]
    end

    API --> Context --> Prompt
    Prompt -->|Structured JSON| Groq["Groq LLM\n(openai/gpt-oss-20b)"]
    Learner -->|Image Upload <= 5 MB| Pillow["In-Memory Pillow\nEXIF Strip & Resize"] --> Vision["Cloudflare Workers AI\n(@cf/meta/llama-3.2-11b-vision-instruct)"]
    Vision -->|Text & Observations Only| Prompt
    Groq --> Verify --> Mastery
    Mastery --> DB[("PostgreSQL + pgvector\n(Neon / Docker)")]
```

### How Personal Tutor Proves Real Learning

Instead of generating generic chat replies or static quizzes, every interaction feeds a persistent learner model:

1. **5-Level Progressive Hint Ladder (`0`–`4`):** Starts with an initial attempt (`0`), steps through a conceptual clue (`1`), related example (`2`), partial solution (`3`), and guided explanation (`4`), then asks a fresh similar problem—never rushing or shaming the learner.
2. **Six Dynamic Teaching Strategies:** Automatically selects from `socratic_questioning`, `worked_example`, `concrete_to_abstract`, `scaffolding`, `retrieval_practice`, and `metacognition` based on mastery scores and hint depth.
3. **Deterministic Verification & Mastery Scoring:**
   - Arithmetic answers are checked safely via Python `ast` expression evaluation (`_safe_arithmetic_answer`) alongside LLM assessment.
   - Concept mastery updates via an attempt-weighted exponential moving average (`update_mastery`) scaled by concept difficulty (`1–5`), classifying each concept as `unknown`, `weak`, `developing`, or `strong`.
   - Spaced-repetition intervals (`next_review_at`) schedule reviews at **+1, +3, +7, or +14 days**, and `weakest_concepts` flags root-cause weak prerequisites.
   - Misconceptions and `LearningObservation` records (`hints_used`, `independent_success`, `teaching_approach`) persist across sessions.
4. **Privacy-Preserving Vision Assistance:** Students can upload a photo or screenshot of handwritten work or a diagram (JPEG, PNG, or WebP, max 5 MB) in `/chat`. The backend validates, strips EXIF metadata, and resizes in memory with Pillow (max 1280 px), analyzes it via Cloudflare Workers AI (`@cf/meta/llama-3.2-11b-vision-instruct`), immediately discards the raw image bytes from memory, and continues the Socratic conversation via Groq.
5. **Multi-Modal Discovery Modules:**
   - **Curiosity Cards (`/`)**: Grade-appropriate Science & Math prompts that launch guided Socratic sessions in `/chat`.
   - **Interactive India Mapping (`/mapping`)**: Region-selection and coordinate-marker challenges using **Leaflet** and local GeoJSON boundaries (no commercial map API key required), scored deterministically with Haversine distance and hint penalties.
   - **Human Values Reflections (`/human-values`)**: Open-ended empathy, honesty, fairness, and responsibility scenarios discussed without judgment via Socratic follow-up questions.
   - **Language Development (`/language-development`)**: Browser Web Speech API (`speechSynthesis`) read-aloud listening practice (with Speaking, Reading, and Writing modules marked as coming soon).
   - **Progress & Achievements (`/progress`, `/profile`)**: Tracks points, 7 unlockable achievements (`Curious Explorer`, `Independent Solver`, `Persistent Problem Solver`, `Mathematical Thinker`, `Question Champion`, `Equipping Scientist`, `Map Navigator`), strong concepts, and areas needing practice.

### Application Routes

| Route                   | View                    | Purpose                                                                                   |
| :---------------------- | :---------------------- | :---------------------------------------------------------------------------------------- |
| `/`                     | Dashboard               | Personalized welcome, featured Curiosity Card, recent activities, quick module links      |
| `/chat`                 | My Tutor                | Adaptive chat sessions, hint-level badges, markdown math/text, read-aloud, image upload   |
| `/mapping`              | Interactive Mapping     | India ADM1 region-finding & location-pinning with progressive clues and progress tracking |
| `/human-values`         | Human Values            | Ethical reflection scenarios that launch non-judgmental tutor discussions                 |
| `/language-development` | Language Development    | Read-aloud listening practice via browser speech synthesis                                |
| `/profile`              | My Profile              | Grade, age band, language, board, interests, learning goals, and mastery breakdown        |
| `/progress`             | Progress & Achievements | Total reward points, unlocked/locked badges, activity history, learning check counts      |
| `/login`, `/register`   | Authentication          | Argon2 password hashing + HS256 Bearer JWT auth                                           |

### Tech Stack

| Layer               | Technologies                                                                                                                                   |
| :------------------ | :--------------------------------------------------------------------------------------------------------------------------------------------- |
| **Frontend**        | Vue 3, Vite, TypeScript, Pinia, Vue Router, Tailwind CSS, Leaflet, Chart.js, `markdown-it`                                                     |
| **Backend**         | FastAPI, Python 3.12, async SQLAlchemy 2, Alembic, Pydantic Settings, Argon2 (`argon2-cffi`), PyJWT, Pillow, `httpx`                           |
| **Database**        | PostgreSQL 16 + `pgvector` (Neon Serverless in production; `pgvector/pgvector:pg16` in local Docker)                                           |
| **AI Providers**    | Groq (`openai/gpt-oss-20b`) for structured tutoring JSON; Cloudflare Workers AI (`@cf/meta/llama-3.2-11b-vision-instruct`) for vision analysis |
| **Deployment & CI** | GitHub Actions (`ruff`, `pytest`, `vue-tsc`, `vitest`, `vite build`), Render (backend), Cloudflare Workers (frontend SPA)                      |

### Repository Layout

```text
.
├── .github/workflows/
│   ├── ci-cd.yml                 # Automated backend/frontend CI & Render deploy hook
│   └── keep-alive.yml            # 10-minute free-tier Render keep-alive ping
├── backend/
│   ├── alembic/                  # Database migrations
│   ├── app/
│   │   ├── api/                  # FastAPI routers (auth, chat, courses, concepts, mastery, profile, discovery, mapping, achievements)
│   │   ├── models/               # SQLAlchemy ORM models
│   │   ├── prompts/              # Tutoring system prompts & 6 pedagogical strategies
│   │   ├── schemas/              # Pydantic request/response schemas
│   │   ├── seed/                 # Seed data (curiosity cards, scenarios, map activities, concept loader, demo profile)
│   │   └── services/             # Groq LLM client, Cloudflare Vision client, mastery & mapping engines
│   └── tests/                    # Pytest unit & integration tests
├── frontend/
│   ├── public/maps/              # Local India ADM1 GeoJSON & metadata
│   ├── src/                      # Vue 3 views, components, Pinia stores, router, API client, Vitest specs
│   └── wrangler.jsonc            # Cloudflare Workers SPA asset configuration
├── CI-CD-setup-guide.md          # Multi-cloud setup & deployment guide
├── docker-compose.yml            # Local PostgreSQL 16 + pgvector service
├── render.yaml                   # Render Blueprint for backend deployment
└── requirements.txt              # Python dependencies
```

---

## Installation & Setup

### Prerequisites

- **Python 3.12**
- **Node.js 20+** and **npm**
- **PostgreSQL 16 with `pgvector`** (via Docker Desktop or [Neon](https://neon.tech/))
- **Groq API Key** ([console.groq.com](https://console.groq.com/)) for AI tutoring responses
- _(Optional)_ **Cloudflare Account ID & API Token** (with Workers AI Read/Run permissions) for `/chat` image uploads

### 1. Clone the Repository

```sh
git clone https://github.com/vidhatrihr/personal-tutor.git
cd personal-tutor
```

### 2. Configure Database (Docker or Neon)

- **Option A — Local Docker PostgreSQL (`pgvector`):**

  ```sh
  docker compose up -d postgres
  ```

  This starts PostgreSQL 16 with `pgvector` at `postgresql+asyncpg://tutor:tutor@localhost:5432/tutor`.

- **Option B — Neon Serverless PostgreSQL:**

  Run `neon deploy` from the repository root (or set `DATABASE_URL` and `DATABASE_URL_UNPOOLED` in `.env.local` / `backend/.env`). The backend automatically normalizes standard `postgresql://` / `postgresql+psycopg://` URLs to `postgresql+asyncpg://` and prefers `DATABASE_URL_UNPOOLED` for long-running async SQLAlchemy processes and Alembic migrations.

### 3. Configure Backend Environment (`backend/.env`)

Create `backend/.env` (the backend reads `backend/.env`, `.env`, and `.env.local`, with host environment variables taking precedence):

```env
# Database (omit if using .env.local from Neon)
DATABASE_URL=postgresql+asyncpg://tutor:tutor@localhost:5432/tutor
# DATABASE_URL_UNPOOLED=postgresql://...

# Authentication (replace with a strong random secret!)
JWT_SECRET_KEY=replace-with-a-long-random-secret-key

# Groq LLM Tutor
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-20b

# Optional: Cloudflare Workers AI Vision (for student image uploads in /chat)
CLOUDFLARE_ACCOUNT_ID=your_cloudflare_account_id
CLOUDFLARE_API_TOKEN=your_cloudflare_api_token
CLOUDFLARE_VISION_MODEL=@cf/meta/llama-3.2-11b-vision-instruct

# Optional: CORS (defaults allow http://localhost:5173, http://127.0.0.1:5173, and workers.dev)
# CORS_ORIGINS=["http://localhost:5173"]
```

#### One-Time Meta License Agreement (Required for Live Image Uploads)

`@cf/meta/llama-3.2-11b-vision-instruct` requires accepting Meta's Llama 3.2 License and Acceptable Use Policy once per Cloudflare account. The backend **never** submits this agreement silently during student uploads. Run this once before using live image uploads:

```sh
curl "https://api.cloudflare.com/client/v4/accounts/$CLOUDFLARE_ACCOUNT_ID/ai/run/@cf/meta/llama-3.2-11b-vision-instruct" \
  -X POST \
  -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{ "prompt": "agree" }'
```

### 4. Start the Backend API

```sh
cd backend
python -m venv .venv

# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r ../requirements.txt
python -m alembic --config alembic.ini upgrade head
uvicorn app.main:app --reload
```

Verify the API is healthy at `http://localhost:8000/health` (`{"status": "ok"}`), check database connectivity at `http://localhost:8000/health/db` (`{"status": "ok", "db": "ok"}`), and browse OpenAPI docs at `http://localhost:8000/docs`.

_(Optional)_ Seed sample concept DAG data or a demo profile (for user `abc` after registering `abc`):

```sh
# From backend/ with venv active:
python -m app.seed.load_concepts app/seed/ai_search.json
python -m app.seed.demo_profile
```

### 5. Start the Frontend

In a new terminal from the repository root:

```sh
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. During local development (`vite`), `/api/*` requests automatically proxy to `http://localhost:8000` (or `VITE_API_URL` if set in `frontend/.env.local`).

### 6. Run Tests & Linting

```sh
# Backend tests (uses SQLite in CI/local test runs)
cd backend
pip install aiosqlite pytest pytest-asyncio httpx ruff
ruff check app tests
DATABASE_URL="sqlite+aiosqlite:///./test.db" JWT_SECRET_KEY="test-secret-key" pytest -v tests/

# Frontend unit tests, type-check, and production build
cd frontend
npm test
npm run type-check
npm run build
```

---

## Usage Examples

### 1. Guided Learner Flow in the Web UI

1. **Create an account & personalize your profile:** Sign up at `/register`, then visit `/profile` to set your grade level (e.g., `Grade 5`), age band (`10-11`), preferred language, curriculum board (`CBSE`), interests (`space exploration, cricket`), and learning goals.
2. **Start from curiosity or math tutoring:** On `/`, click **Explore** on a Curiosity Card (e.g., _"How does a flower become a fruit?"_) or open **My Tutor** (`/chat`). New users are automatically provisioned with a **Grade 5 Mathematics** course covering 5 prerequisite-linked concepts (`Multiplication as equal groups` → `Division as equal grouping` → `Division with remainders`, plus word problems).
3. **Learn with progressive hints:** If you reply _"I'm stuck"_ or _"hint"_, the tutor escalates through hint levels `1 → 4` and adapts its strategy (`worked_example`, `scaffolding`, `retrieval_practice`), updating mastery and recording misconceptions. Click **Read aloud** on any tutor bubble to hear it spoken aloud.
4. **Upload handwritten work:** Click the image button in `/chat` to attach a JPEG/PNG/WebP photo (≤ 5 MB) with an optional note. Vision analysis extracts visible steps and flags anything blurry before the tutor asks a guiding question.
5. **Practice mapping & values:** Visit `/mapping` to click Indian states or drop markers near historical/cultural landmarks with progressive clues, or visit `/human-values` to reflect on classroom empathy and fairness scenarios.
6. **Review mastery & rewards:** Check `/profile` for strong vs. developing/weak concepts and `/progress` for total points and unlocked achievement badges.

#### Start an Adaptive Tutor Turn & Check Mastery

```sh
# 4. Create a chat session (assuming course_id=1)
SESSION_ID=$(curl -s -X POST http://localhost:8000/api/chat/sessions \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"course_id":1,"title":"Division practice"}' | python -c "import sys, json; print(json.load(sys.stdin)['id'])")

# 5. Send a message (returns structured TutorResponse metadata in response_metadata)
curl -s -X POST "http://localhost:8000/api/chat/sessions/$SESSION_ID/messages" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"role":"user","content":"I am stuck on 24 divided by 5"}'

# 6. Upload a handwritten problem photo (JPEG/PNG/WebP <= 5 MB)
curl -s -X POST "http://localhost:8000/api/chat/sessions/$SESSION_ID/images" \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@./worksheet.jpg" \
  -F "message=Can you check my second step?"

# 7. Inspect updated concept mastery & learning observations
curl -s http://localhost:8000/api/mastery -H "Authorization: Bearer $TOKEN"
curl -s http://localhost:8000/api/profile/learning-observations -H "Authorization: Bearer $TOKEN"
```

---

## Deployment

- **Backend (Render):** Defined in [`render.yaml`](render.yaml) — installs `requirements.txt`, runs `alembic upgrade head`, and starts Uvicorn.
- **Frontend (Cloudflare Workers):** Defined in [`frontend/wrangler.jsonc`](frontend/wrangler.jsonc) with SPA fallback (`single-page-application`) and `VITE_API_URL` pointing to the deployed Render backend.
- **CI/CD Pipeline:** [`.github/workflows/ci-cd.yml`](.github/workflows/ci-cd.yml) runs `ruff`, `pytest`, `vue-tsc`, `vitest`, and `vite build` on every PR and push to `main`, then triggers the Render deploy hook.
- **Keep-Alive Ping (Free Tier):** [`.github/workflows/keep-alive.yml`](.github/workflows/keep-alive.yml) pings `GET https://personal-tutor-backend.onrender.com/health` every 10 minutes without hitting PostgreSQL (`GET /health` returns `{"status": "ok"}` in memory so Neon Serverless stays idle when unused).

### Keep-Alive & Post-Idle Verification (Render + Cloudflare)

Because Render's free tier spins down after 15 minutes of inactivity and GitHub Actions pauses scheduled workflows after **60 days without repo commits** (and may delay cron runs under load), pair the workflow with a free external monitor (**cron-job.org** every 10 min or **UptimeRobot** every 5 min) pointing to `https://personal-tutor-backend.onrender.com/health`.

To verify everything stays warm after 15+ minutes of no user traffic:

1. Run **Actions → Keep-Alive Ping → Run workflow** once to confirm an immediate `HTTP 200` (`Keep-alive OK`).
2. After 15+ minutes idle, check the monitor history or run:
   ```sh
   curl -i -w "\nTotal time: %{time_total}s\n" https://personal-tutor-backend.onrender.com/health
   ```
   A warm instance responds with `HTTP 200` (`{"status":"ok"}`) in under 1–2s (vs. 30–60s on a cold start).
3. Open <https://personal-tutor-frontend.vidhatrihr.workers.dev> and check the browser Network tab to verify `/api/*` requests to Render succeed immediately without cold-start delays or CORS errors.

See [`CI-CD-setup-guide.md`](CI-CD-setup-guide.md) for the complete multi-cloud setup and external monitor walkthrough.

---

## Interactive Mapping Attribution

The `/mapping` module uses local GeoJSON vector boundaries (`frontend/public/maps/india-adm1.geojson`, metadata in `frontend/public/maps/india-adm1.metadata.json`):

- **Dataset source:** DataMeet India community via [geoBoundaries gbOpen IND ADM1](https://www.geoboundaries.org/api/current/gbOpen/IND/ADM1/) (boundary year `2011`, build date `Nov 06, 2026`, source update `Nov 11, 2024`)
- **Licence:** Creative Commons Attribution 2.5 India (`CC BY 2.5 IN`, <https://creativecommons.org/licenses/by/2.5/in/>)
- **Educational note:** Check the dataset metadata and verify boundary representations with a teacher before presenting them as an examination-accurate India political map.

To re-download the static GeoJSON dataset manually:

```sh
curl -s https://www.geoboundaries.org/api/current/gbOpen/IND/ADM1/
# Fetch the `simplifiedGeometryGeoJSON` URL returned by the metadata endpoint and save to:
# frontend/public/maps/india-adm1.geojson
```
