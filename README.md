# AI Customer Support — Harbor & Pine

Automated customer support email pipeline and admin dashboard for **Harbor & Pine**, built with **FastAPI**, **Pydantic AI**, **Supabase Postgres**, **Gmail API**, and a **React + shadcn/ui** dashboard.

## How It Works

1. **Email Ingestion & Guards** ([`app/poller.py`](app/poller.py), [`app/pipeline.py`](app/pipeline.py), [`app/guards.py`](app/guards.py)):
   - Polls Gmail for inbox messages without the `ai-processed` label.
   - Deduplicates messages atomically in the `events` table (`db.start_event`), skips self-sent/auto-submitted/bulk mail, and skips threads already labeled `needs-human`.
2. **AI Triage & Decision Pipeline** ([`app/ai/`](app/ai/)):
   - **Classifier** ([`classifier.py`](app/ai/classifier.py)): Routes the thread to a section (`paddle-boards`, `shelving`, `returns-and-warranty`, `shipping`, `other`), detects language, checks `needs_human` escalation triggers, and drafts a localized escalation acknowledgement.
   - **Support Agent** ([`agent.py`](app/ai/agent.py)): Queries the Postgres `knowledge_base` table via `list_sections()` and `get_section()` tools, checks `brand-and-tone` and `escalation-rules`, drafts a plain-text reply, and extracts structured product `Issue` details.
   - **Deterministic Decision** ([`rules.py`](app/ai/rules.py), [`decide.py`](app/ai/decide.py)): Python enforces final escalation rules (attachments, missing KB coverage, promised actions, missing order/part details, or colleague-only resolution steps like `ship-part`, `ship-panels`, `new-board`, `patch-kit`, `exchange`, `full-replacement`).
3. **Reply, Labeling & Persistence** ([`app/gmail.py`](app/gmail.py), [`app/db.py`](app/db.py)):
   - Sends the reply in the existing Gmail thread, stores ticket and message records in Supabase (`tickets`, `messages`, `events`), and applies `ai-processed` (plus `needs-human` when escalated).
4. **Admin Dashboard** ([`dashboard/`](dashboard/), [`app/main.py`](app/main.py)):
   - React + TypeScript + Tailwind + shadcn/ui SPA built to `dashboard/dist` and served directly by FastAPI at `/`.
   - Allows inspecting `events`, reading `tickets` + conversation threads + `proposed_action`, triggering manual inbox polls, and editing `knowledge_base` entries live.

## Project Structure

```text
ai-customer-support/
├── app/
│   ├── ai/
│   │   ├── agent.py          # Pydantic AI reply agent + KB tools + output validator
│   │   ├── classifier.py     # Email triage & section classification agent
│   │   ├── decide.py         # Combines classifier, agent, and rules into a Decision
│   │   ├── rules.py          # Deterministic issue resolution logic
│   │   └── schemas.py        # Pydantic models (Classification, Issue, AgentReply, Decision)
│   ├── config.py             # Pydantic Settings loaded from .env / environment
│   ├── db.py                 # Psycopg Postgres helpers (events, tickets, messages, KB)
│   ├── gmail.py              # Gmail API client and thread/header formatting helpers
│   ├── guards.py             # Loop/auto-reply/bulk-mail guards
│   ├── main.py               # FastAPI API, Basic Auth, /poll cron trigger, static dashboard
│   ├── pipeline.py           # End-to-end message processing & retry/failure tracking
│   └── poller.py             # poll_once() and continuous polling loop
├── dashboard/                # Vite + React + TypeScript + shadcn/ui admin dashboard
├── evals/
│   ├── golden_emails.py      # 18 golden evaluation cases
│   └── run_evals.py          # Pydantic Evals runner with rate-limit retry & backoff
├── knowledge_base/           # Markdown source files seeded into Supabase (6 sections, 20 entries)
├── playground/               # Interactive/IDE scripts to test the AI pipeline without Gmail
│   ├── common.py
│   ├── interactive.py
│   ├── test_question.py
│   └── test_scenarios.py
├── scripts/
│   ├── get_refresh_token.py  # One-time Gmail OAuth2 refresh token helper
│   ├── gmail_check.py        # Gmail connectivity sanity check
│   └── seed_knowledge_base.py# Parses knowledge_base/*.md and upserts into Supabase
├── supabase/
│   └── migrations/           # Postgres schema & RLS setup
├── Dockerfile                # Multi-stage Node + Python image (uses $PORT, default 8080)
├── docker-compose.yml        # Local/VPS multi-service setup (api + poller)
└── pyproject.toml
```

## Prerequisites

- **Python** `>= 3.13` and [`uv`](https://docs.astral.sh/uv/)
- **Node.js** `22+` and `npm` (for building `dashboard/`)
- **Supabase** project (Postgres database) and Supabase CLI
- **Google Cloud** OAuth desktop client (`credentials.json`) with Gmail API enabled
- **LLM API key** (e.g. `GROQ_API_KEY` or Anthropic, depending on `CLASSIFIER_MODEL` / `AGENT_MODEL`)

## Setup

### 1. Install dependencies

```bash
uv sync --all-groups
npm --prefix dashboard install
```

### 2. Configure environment variables

Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

| Variable | Description |
| :--- | :--- |
| `GOOGLE_CLIENT_ID` | Google OAuth client ID |
| `GOOGLE_CLIENT_SECRET` | Google OAuth client secret |
| `GOOGLE_REFRESH_TOKEN` | Gmail refresh token (generate via `scripts/get_refresh_token.py`) |
| `DATABASE_URL` | Supabase Postgres connection string |
| `GROQ_API_KEY` | Model provider API key |
| `CLASSIFIER_MODEL` | Pydantic AI model string for triage (e.g. `groq:qwen/qwen3.8-27b`) |
| `AGENT_MODEL` | Pydantic AI model string for replies (e.g. `groq:openai/gpt-oss-120b`) |
| `POLL_INTERVAL_SECONDS` | Polling interval in seconds for `app.poller` (default `60`) |
| `DASHBOARD_USERNAME` | Admin dashboard username (default `admin`) |
| `DASHBOARD_PASSWORD` | Admin dashboard password (required to enable login) |
| `POLL_SECRET` | Shared secret for external `POST /poll` (`X-Poll-Secret` header) |
| `PYDANTIC_AI_NO_BANNER` | Set to `1` to hide Pydantic AI startup banner |

To generate `GOOGLE_REFRESH_TOKEN` from `credentials.json` (run from `scripts/`):

```bash
cd scripts && uv run python get_refresh_token.py
```

### 3. Push database schema & seed the knowledge base

Link your Supabase project and push the migration:

```bash
supabase login
supabase link --project-ref <your-project-ref>
supabase db push --remote
```

Seed the 6 Markdown sections (20 entries) from `knowledge_base/` into Supabase:

```bash
uv run python -m scripts.seed_knowledge_base
```

*(Re-running the seed script updates entries in place via `ON CONFLICT (section, title)`. After editing entries in the dashboard, avoid re-running the seed script unless you want to overwrite dashboard edits.)*

## Running Locally

### Production-style (single server serving API + built dashboard)

```bash
npm --prefix dashboard run build
uv run uvicorn app.main:app --port 8080
```

In a second terminal, run the continuous poller if you want automatic inbox polling:

```bash
uv run python -m app.poller
```

### Development mode (hot reload)

Run each in its own terminal:

```bash
uv run fastapi dev app/main.py
cd dashboard && npm run dev
uv run watchfiles "python -m app.poller" app .env
```

Vite proxies `/api/*` requests to `http://127.0.0.1:8000` (configured in [`dashboard/vite.config.ts`](dashboard/vite.config.ts)).

### Docker Compose

```bash
docker compose up -d --build
```

Starts both `api` (bound to `127.0.0.1:8080`) and `poller` (`python -m app.poller`).

## Remote Deployment (Without a VPS)

The multi-stage [`Dockerfile`](Dockerfile) builds the dashboard and runs `uvicorn` on `${PORT:-8080}`, making it compatible with free-tier PaaS hosts (such as Render):

1. Deploy the repository as a **Docker** web service with health check path `/health`.
2. Add all `.env` variables (including `DASHBOARD_PASSWORD` and `POLL_SECRET`) in the host's Environment Variables settings.
3. Schedule an external cron job (e.g., `cron-job.org` or GitHub Actions) every 1–5 minutes to trigger polling:
   ```bash
   curl -fsS -X POST "https://<your-app-url>/poll" \
     -H "X-Poll-Secret: <your-poll-secret>"
   ```

## Playground & Evaluations

### Playground (test the AI pipeline without Gmail)

Scripts in [`playground/`](playground/) call `app.ai.decide.decide()` directly and work both in the VS Code Interactive Window (`# %%` cells) and via Python:

- [`playground/test_question.py`](playground/test_question.py) — test a single customer question by editing `SUBJECT` and `QUESTION`.
- [`playground/test_scenarios.py`](playground/test_scenarios.py) — run 1 or all 7 built-in scenarios (sizing, slow leak, multi-turn valve check, damaged panel, refund escalation, attachments).
- [`playground/interactive.py`](playground/interactive.py) — terminal multi-turn conversation loop.

### Evaluations

Evaluations use `pydantic-evals` against 18 curated customer emails in [`evals/golden_emails.py`](evals/golden_emails.py), executed by [`evals/run_evals.py`](evals/run_evals.py):

- **Evaluators:**
  - `SectionMatches`: checks `Decision.section` against the expected section (`paddle-boards`, `shelving`, `returns-and-warranty`, `shipping`, `other`).
  - `ActionMatches`: checks `Decision.action` against the expected action (`reply` or `escalate`).
- **Golden dataset coverage (`GOLDEN_EMAILS`):**
  - Product Q&A and multilingual replies (English & German paddle-board sizing, shelving assembly, replacement-part shipping times, returns for other Harbor & Pine products).
  - Troubleshooting & missing-info flows (slow leak valve check before vs. after, missing pump/screws with vs. without order number, cracked shelving panel, wrong finish).
  - Escalation triggers (angry refund request, specific late order status, request for a human call, prompt injection, unknown topic).
- **Rate-limit resilience:** Runs sequentially (`MAX_CONCURRENCY = 1`) and retries transient API errors (`ModelRateLimitError`, `ModelUnavailableError`, `ModelTimeoutError`, `ModelConnectionError`, and HTTP `429`/`502`/`503`/`529`) up to `MAX_RETRIES = 6` times using the provider's `retry_after` header or exponential backoff (`5s`–`65s` with jitter).

Run the suite from the project root (requires seeded `knowledge_base` and valid `.env` credentials):

```bash
uv run python -m evals.run_evals
```

## Schemas

### Database Schema ([`supabase/migrations/20261205135106_create_tables.sql`](supabase/migrations/20261205135106_create_tables.sql))

Row Level Security (RLS) is enabled on all four tables:

| Table | Key Columns | Purpose |
| :--- | :--- | :--- |
| `events` | `id`, `gmail_message_id` (unique), `status` (`processing \| processed \| skipped \| failed`), `attempts`, `error`, `result` (`jsonb`), `created_at`, `processed_at` | Tracks each Gmail message for idempotent claims and retry tracking (`MAX_ATTEMPTS = 3`). |
| `tickets` | `id`, `gmail_thread_id` (unique), `customer_email`, `subject`, `category`, `status` (`open \| answered \| escalated`), `proposed_action`, `created_at`, `updated_at` | One support ticket per Gmail thread, storing latest status and colleague action. |
| `messages` | `id`, `ticket_id` (FK → `tickets.id`, cascade delete), `gmail_message_id` (unique), `direction` (`in \| out`), `from_address`, `body`, `created_at` | Full inbound/outbound message history per ticket (`messages_ticket_id_idx` on `ticket_id`). |
| `knowledge_base` | `id`, `section`, `title`, `content`, `updated_at`, unique `(section, title)` | Stores Markdown KB sections queried by the agent and edited in the dashboard. |

### AI & Decision Schemas ([`app/ai/schemas.py`](app/ai/schemas.py), [`app/ai/rules.py`](app/ai/rules.py))

- **`Section`**: `"paddle-boards" | "shelving" | "returns-and-warranty" | "shipping" | "other"`
- **`Classification`** (classifier output): `section`, `language`, `needs_human`, `reason`, `acknowledgement` (localized note used when escalating).
- **`Issue`** (optional structured problem extracted by `support_agent`):
  - `product`: `"paddle-board" | "shelving"`
  - `problem`: `"missing-accessory" | "slow-leak" | "seam-split" | "missing-hardware" | "damaged-panels" | "damaged-frame" | "wrong-finish"`
  - `order_number`, `days_since_delivery`, `valve_checked`, `part_numbers` (e.g. `["HP-S3-04"]`)
- **`AgentReply`** (support agent output): `action` (`"reply" | "escalate"`), `reply`, `reasoning`, `enough_information`, `promises_an_action`, `issue` (`Issue | None`).
- **`Decision`** (final pipeline output from `decide()`): `action`, `section`, `reply`, `reason`, `proposed_action`.
  - [`resolve_issue()`](app/ai/rules.py) maps `Issue` to either a customer step (`"valve-check"`, `"ask-details"`, which sends a reply) or an escalation `proposed_action` (`"ship-part"`, `"new-board"`, `"patch-kit"`, `"ship-hardware-kit"`, `"exchange"`, `"full-replacement"`, `"ship-panels"`, `"escalate"`).

## API Endpoints

- `GET /health` — unauthenticated health check (`{"status": "ok"}`)
- `POST /poll` — cron poll trigger (requires `X-Poll-Secret` matching `POLL_SECRET`)
- **Dashboard API** (HTTP Basic Auth via `DASHBOARD_USERNAME` / `DASHBOARD_PASSWORD`):
  - `GET /api/login` — verify credentials
  - `GET /api/events` — list recent processed email events
  - `GET /api/tickets` — list support tickets
  - `GET /api/tickets/{ticket_id}/messages` — list messages in a ticket thread
  - `GET /api/knowledge-base` — list all knowledge base entries
  - `PUT /api/knowledge-base/{entry_id}` — update an entry's title and content
  - `POST /api/poll` — trigger an immediate poll from the dashboard
