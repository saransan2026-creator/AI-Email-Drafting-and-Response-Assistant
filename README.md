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

To generate replies locally, install [Ollama](https://docs.ollama.com/quickstart), start it, and download the model:

```sh
ollama pull gemma3:4b
```

Set `AI_PROVIDER=ollama`, `OLLAMA_BASE_URL=http://127.0.0.1:11434`, and `OLLAMA_MODEL=gemma3:4b` in `backend/.env`. These settings are already in the local file. Restart FastAPI after editing it. Ollama runs on the same computer as the backend. For OpenAI instead, set `AI_PROVIDER=openai`, `OPENAI_API_KEY`, and optionally `OPENAI_MODEL`. Apply the latest migration with `uv run alembic upgrade head` when updating an existing database.

### Optional AWS Bedrock provider

The backend defaults to Ollama. Set `USE_AWS_BEDROCK=true` in `backend/.env` to use Bedrock for a click on **Generate reply**. Set it to `false` to use Ollama. When the flag is absent, Ollama is the default, while an explicitly configured legacy `AI_PROVIDER=openai` still selects OpenAI. There is no automatic fallback or automatic retry of a Bedrock invocation.

Before selecting Bedrock, check your AWS account plan and remaining credits, the model's availability in your Region, and its current price in the [Bedrock pricing page](https://aws.amazon.com/bedrock/pricing/). Bedrock calls are metered even when eligible credits cover them. The AWS identity needs `bedrock:InvokeModel` permission. Start with an AWS profile for local development or an IAM role when deployed.

```env
USE_AWS_BEDROCK=true
AWS_REGION=us-east-1
BEDROCK_MODEL_ID=amazon.nova-micro-v1:0
AWS_PROFILE=email-assistant
```

Alternatively, set `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` in `backend/.env`, plus `AWS_SESSION_TOKEN` for temporary credentials. Never put AWS credentials in the frontend. Restart FastAPI after changing `.env`. The model ID can be changed there without code changes. To stop Bedrock calls, set `USE_AWS_BEDROCK=false` and restart FastAPI.

### Optional Google Gemini provider

Create an API key in a [Google AI Studio Free Tier project](https://aistudio.google.com/apikey), and check that the selected model is available under that project's [active rate limits](https://aistudio.google.com/rate-limit?timeRange=last-28-days). Keep billing disabled on that project if you require zero Gemini charges. Free Tier prompts and replies may be used to improve Google's products; use sample email content if that is unsuitable for your data. See Google's [pricing](https://aistudio.google.com/docs/pricing) and [billing](https://aistudio.google.com/docs/billing) pages before enabling it.

In `backend/.env`, add your key, set the model, and enable the Gemini flag:

```env
USE_GEMINI=true
USE_AWS_BEDROCK=false
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_API_KEY=your-free-tier-project-key
```

Restart FastAPI after editing the file. Change `GEMINI_MODEL` to switch models without code changes, after confirming the replacement model's free-tier eligibility in your project. `USE_GEMINI=false` disables Gemini and leaves the existing provider selection in place. `USE_AWS_BEDROCK=true` still selects Bedrock when Gemini is disabled, and `USE_AWS_BEDROCK=false` selects Ollama. Setting both flags to `true` is rejected before any provider call. If `USE_GEMINI` is absent, the earlier `AI_PROVIDER=gemini` setting continues to work when `USE_AWS_BEDROCK` is absent. Gemini makes one generation request with no automatic retry or paid-provider fallback. Never add the Gemini key to the frontend or commit `backend/.env`.

Open the interactive API docs at [localhost:8000/docs](http://127.0.0.1:8000/docs). The current draft endpoints are for local development and have no authentication. Use sample emails.

| Endpoint | Result |
| --- | --- |
| `GET /health` | API process status |
| `GET /ready` | Database connectivity |
| `POST /api/v1/drafts` | Creates a draft and returns `201` with a `Location` header |
| `GET /api/v1/drafts?status=all&limit=20&offset=0` | Lists drafts with pending/completed status |
| `GET /api/v1/drafts/{draft_id}` | Returns a saved draft or `404` for an unknown ID |
| `GET /api/v1/dashboard?from=YYYY-MM-DD&to=YYYY-MM-DD` | Returns counts, UTC daily trends, provider usage, and recent activity |
| `POST /api/v1/drafts/{draft_id}/generate` | Generates and stores a reply |
| `GET /api/v1/drafts/{draft_id}/generations` | Lists saved generated replies |
| `PATCH /api/v1/drafts/{draft_id}/generations/{generation_id}` | Saves edits while preserving the original reply |

The dashboard counts a draft as **completed** once it has a saved generated reply; the app does not send email. Failed generation counts begin with migration `0004`, because earlier failures were not stored. Provider usage counts saved replies. Older replies are attributed to a provider only when their model name identifies it reliably; the rest appear as other/unknown. Dashboard day boundaries use UTC. This local application has no user accounts, so dashboard totals include every draft in its database.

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

Open [localhost:3000](http://localhost:3000). Use **Write reply** to enter an email and preferences, then select **Generate reply**. The app saves the draft first and generates a reply in the same workspace. **Save draft** stores it without generating. Both actions give the draft its own URL, which loads from the backend after refresh. On a saved draft, select **Edit draft**, change the email or preferences, and select **Save changes**. Regenerate the reply if you want it to reflect those changes. For a backend on a different address, copy `frontend/.env.example` to `frontend/.env.local` and set `BACKEND_URL`.

The sidebar opens the **Dashboard**, **Write reply**, and **Drafts** pages. The dashboard shows actual PostgreSQL counts, provider usage, date-filtered trends, and recent activity. Open a pending draft to generate its reply. You can edit the generated subject and body, save changes, or copy the reply. Generations and edits load again after refresh. If the provider fails or the response is invalid, the app shows an error and leaves earlier generations intact.

To run the browser tests, start both apps with the backend pointed at a migrated test database. The tests create a sample draft in that database.

```sh
cd frontend
npx playwright install chromium
npm run test:e2e
```
