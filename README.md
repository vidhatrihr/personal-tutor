# Personal Tutor

An AI tutor for every learner: help students find where they are stuck, learn in their language and at their level, and demonstrate understanding through assessment.

## Stack

- **Frontend:** Vue 3, Vite, TypeScript, Pinia, Tailwind CSS, Chart.js
- **Backend:** FastAPI, Python 3.12, async SQLAlchemy
- **Database:** PostgreSQL with pgvector
- **Tutor/assessment:** provider-backed LLMs, multilingual embeddings, retrieval-augmented tutoring, and mastery tracking (integration points are not implemented yet)
- **Documents:** PDF, PowerPoint, and OCR ingestion (planned)
- **Deployment:** Docker; frontend and backend can be deployed independently

## Repository layout

```text
backend/       FastAPI application
frontend/      Vue application
docker/        Container build files
docker-compose.yml
```

## Run locally

To use Neon, run `neon deploy` from the repository root to provision the configured PostgreSQL service and write its connection variables to `.env.local`. The backend loads that file automatically and prefers Neon's unpooled connection URL for its long-running async SQLAlchemy process. Environment variables supplied by the host take precedence over local env files. To use local Docker PostgreSQL instead, do not run `neon deploy` and use the local database URL in `backend/.env`.

1. Copy `backend/.env.example` to `backend/.env` and set a strong, unique `JWT_SECRET_KEY`.
2. For local Docker PostgreSQL, start the pgvector service:

   ```sh
   docker compose up -d postgres
   ```

3. Start the API:

   ```sh
   cd backend
   python -m venv .venv
   # Activate .venv, then:
   pip install -r requirements.txt
   python -m alembic --config alembic.ini upgrade head
   uvicorn app.main:app --reload
   ```

4. In another terminal, start the frontend:

   ```sh
   cd frontend
   npm install
   npm run dev
   ```

The API health check at `http://localhost:8000/health` verifies both the API and its PostgreSQL connection; interactive API docs are at `http://localhost:8000/docs`. Run `npm run build` from the repository root to build the frontend. The frontend starter currently provides the tutor workspace UI; AI responses and persistence are not wired up yet.

## Authentication (JWT)

Auth endpoints live under `/api/auth` and require PostgreSQL to be running:

- `POST /api/auth/register` — create an account (`email`, `username`, `password`)
- `POST /api/auth/login` — returns a JWT `access_token` (Bearer)
- `POST /api/auth/logout` — stateless logout; the client discards its token
- `GET /api/auth/me` — protected, returns the current user (pass `Authorization: Bearer <token>`)

The frontend provides `/login` and `/register` pages, redirects to the home page (`/`) after either succeeds, and clears the stored token on logout. Protected application routes require a valid Bearer token. Passwords are hashed with argon2 and tokens are signed with HS256 using `JWT_SECRET_KEY`.

Set `backend/.env` (copy `backend/.env.example`) with a strong `JWT_SECRET_KEY` before running locally.

## Initial system shape

1. **Ingestion:** upload course material, extract and clean text, split by topic, embed, and store chunks with source metadata.
2. **Tutor loop:** use learner context and retrieved chunks to explain, ask a check question, and adapt based on the learner's response.
3. **Assessment:** generate questions from course material, grade free-text answers against a rubric, and update mastery.
4. **Learner model:** track users, concepts, mastery, attempts, and misconceptions.

These are the product direction, not implemented services. Keep the first implementation focused: plain Python orchestration is preferred until the tutor workflow requires more.
