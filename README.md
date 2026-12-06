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

## Interactive Mapping Skills

The `/mapping` route provides interactive region-selection and location-marker activities using **Leaflet** and local GeoJSON vector boundaries (no commercial map API key or external tile server required).

- **Static map asset:** `frontend/public/maps/india-adm1.geojson` (metadata in `frontend/public/maps/india-adm1.metadata.json`)
- **Dataset source:** DataMeet India community via [geoBoundaries gbOpen IND ADM1](https://www.geoboundaries.org/api/current/gbOpen/IND/ADM1/) (boundary year `2011`, build date `Nov 06, 2026`, source update `Nov 11, 2024`)
- **Licence:** Creative Commons Attribution 2.5 India (`CC BY 2.5 IN`, <https://creativecommons.org/licenses/by/2.5/in/>)
- **Important educational note:** Check the dataset metadata and verify the boundary representation with a teacher before presenting it as an examination-accurate India political map.

To re-download the static GeoJSON dataset manually:

```sh
curl -s https://www.geoboundaries.org/api/current/gbOpen/IND/ADM1/
# Fetch the `simplifiedGeometryGeoJSON` URL returned by the metadata endpoint and save to:
# frontend/public/maps/india-adm1.geojson
```

## Student Image Upload & Cloudflare Vision

Students can attach a photograph or screenshot (JPEG, PNG, or WebP, max 5 MB) in `/chat` (`POST /api/chat/sessions/{session_id}/images`). Uploaded images are validated and resized in memory with Pillow, interpreted via Cloudflare Workers AI (`@cf/meta/llama-3.2-11b-vision-instruct`), and immediately discarded from memory; only text analysis and metadata are stored, and Groq continues the conversation in the existing `ChatSession`.

### Environment variables (`backend/.env`)

Copy `backend/.env.example` to `backend/.env` and configure:

- `CLOUDFLARE_ACCOUNT_ID` — your Cloudflare account ID
- `CLOUDFLARE_API_TOKEN` — Cloudflare API token with Workers AI Read/Run permissions
- `CLOUDFLARE_VISION_MODEL=@cf/meta/llama-3.2-11b-vision-instruct`

### One-time Meta license agreement (required before first live image upload)

`@cf/meta/llama-3.2-11b-vision-instruct` requires accepting Meta's Llama 3.2 License and Acceptable Use Policy once per Cloudflare account. The backend **never** submits this agreement silently during student uploads. Run this one-time setup command yourself before enabling live uploads:

```sh
curl "https://api.cloudflare.com/client/v4/accounts/$CLOUDFLARE_ACCOUNT_ID/ai/run/@cf/meta/llama-3.2-11b-vision-instruct" \
  -X POST \
  -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{ "prompt": "agree" }'
```
