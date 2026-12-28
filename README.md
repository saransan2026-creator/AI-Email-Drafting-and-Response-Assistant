# AI Email Drafting and Response Assistant

## Run the backend

You need Python 3.12 or newer, `uv`, and a dedicated PostgreSQL development database.

```sh
cd backend
uv sync
cp .env.example .env
```

Set `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD` in `backend/.env`. The default database name in the template is `email_assistant`. Create it once with your PostgreSQL admin account:

```sh
createdb -h localhost -p 5432 -U postgres email_assistant
```

Then run these commands from `backend/`:

```sh
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

Open the interactive API docs at [localhost:8000/docs](http://127.0.0.1:8000/docs). The current draft endpoints are for local development and have no authentication. Use sample emails.

| Endpoint | Result |
| --- | --- |
| `GET /health` | API process status |
| `GET /ready` | Database connectivity |
| `POST /api/v1/drafts` | Creates a draft and returns `201` with a `Location` header |
| `GET /api/v1/drafts/{draft_id}` | Returns a saved draft or `404` for an unknown ID |

Example create request:

```json
{
  "subject": "Meeting request",
  "email_body": "Are you available on Thursday?",
  "instructions": "Politely decline and ask for another time.",
  "tone": "professional",
  "length": "short"
}
```

## Test against PostgreSQL

Create a separate PostgreSQL test database. The tests create sample draft rows in it. Run these commands from `backend/` with your test database URL.

```sh
export TEST_DATABASE_URL='postgresql+psycopg://email_app:change-me@localhost:5432/email_assistant_test'
DATABASE_URL="$TEST_DATABASE_URL" uv run alembic upgrade head
uv run pytest
```

## Run the frontend

With the backend running, open a second terminal. Use Node.js 20.9 or newer.

```sh
cd frontend
npm ci
npm run dev
```

Open [localhost:3000](http://localhost:3000), fill out the form, and select **Save draft**. The saved draft has its own URL and is loaded from the backend whenever the page is refreshed. For a backend on a different address, copy `frontend/.env.example` to `frontend/.env.local` and set `BACKEND_URL`.

To run the browser tests, start both apps with the backend pointed at a migrated test database. The tests create a sample draft in that database.

```sh
cd frontend
npx playwright install chromium
npm run test:e2e
```
