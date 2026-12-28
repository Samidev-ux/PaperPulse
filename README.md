# PaperPulse

PaperPulse is a local client–server system that collects new research papers every day and gives engineers and students one place to browse, search, save, and track them.

New work in AI and machine learning is spread across several sites, and hundreds of papers appear every day. Checking those sites by hand does not scale, the same paper is easy to save twice, and browser bookmarks do not record reading progress or warn you when a topic you follow is published. PaperPulse keeps one stored copy of each paper and serves every screen from that database.

## How it works

The server fetches papers from public research APIs on a schedule. arXiv supplies the papers. Semantic Scholar supplies citation counts. Each new paper is given a category, stored in PostgreSQL, and matched against the alerts people have set. A background scheduler runs the daily fetch while the API keeps answering requests, and the server also runs a catch-up fetch each time it starts. Only one fetch runs at a time, and an interrupted fetch resumes from its checkpoint. An admin can also start a fetch by hand.

The client is a console application. People register, log in, and then browse, search, react, keep a reading list, and manage alerts. The client always reads stored data. It never calls arXiv or Semantic Scholar itself.

The database is the single source of truth. A paper that already exists is skipped, so the same work is not stored twice. A failed fetch does not move the window forward, so the next run retries the papers it missed.

## Implemented features

- Sign up, log in and log out, with Admin and User roles.
- Users can view the paper categories.
- Browse papers in a date range or in a category, and open a paper's details.
- Keyword search on title and abstract, with date and category filters.
- Sort by Most relevant (ratings, likes, citations and recency), Top rated, Most cited or Newest.
- Like or dislike a paper, and rate it 1 to 5 stars with an optional review.
- A reading list with Unread, Reading and Done status.
- Every list is paged.
- Alerts by followed category and keyword after each fetch, shown in the client and sent as one email digest. A paper alerts each user once, and unsent email is retried.
- Admins are alerted when a source rejects its API key.
- A three-line summary for each new paper, and an AI category when the rules cannot decide. The provider is Hugging Face, or any OpenAI-compatible API such as Groq (`AI_BASE_URL`, `AI_API_KEY`, `AI_MODEL`). Without a key in `.env`, or if the provider fails, the summary is the opening of the abstract.
- Admins can view sources and their status, update a source URL or API key, and turn a source on or off.
- Admins can add a category; its last 7 days of papers are fetched straight away.
- Fetching from arXiv, with Semantic Scholar citation counts, no duplicate papers, and rule-based categories.
- Fetches run daily, at server start, and from "Fetch now". Only one runs at a time, and an interrupted fetch resumes.
- Retries and error handling for source failures, and a 6-hour pause after 5 failed runs.
- Admins can read the fetch logs.
- "New today" lists the papers PaperPulse stored today.
- Alerts are emailed only after you verify your address (Alert settings); unread alerts are marked `*`.
- SMTP login and STARTTLS are supported for a real mail server.
- A like, dislike, rating or saved paper can be taken back.
- Citation counts are refreshed, and rule-based summaries are redone by AI when a token is set.
- More than one server process can run against one database; only one fetches at a time.

## Web app

The browser frontend is in `web/` (React, TypeScript, Vite). It needs Node.js 24.

```bash
cd web
npm ci
npm run build
```

Start the server as usual and open <http://localhost:8000>.

While developing, run the server and then `npm run dev` in `web/`, and open the address it prints.
Checks: `npm run lint`, `npm test`, `npm run build`.

## Categories and summaries

A paper’s category comes from the source category code first, then from keyword rules. When neither decides, a small AI step may pick one category from the fixed list. If nothing decides, the paper is Uncategorised.

AI has only those two jobs, and both use the title and abstract already stored:

- Rewrite the abstract as three short lines: problem, approach, and result.
- Choose a category when the rules cannot.

Likes, citations, duplicates, search results, and alerts come from stored data and rules, not from the model. There is no retrieval-augmented generation, no embeddings, and no vector database. If the model is unavailable, the fetch still finishes: the summary falls back to the opening of the abstract, the category stays Uncategorised, and browsing, search, the reading list, and alerts keep working.

## What this system does not do

- It does not download or host paper PDFs.
- It does not let users publish papers.
- It does not call external research APIs from the client.

## Stack

- Python
- FastAPI for the server, including generated OpenAPI docs
- A console client built with `requests`
- PostgreSQL with SQLAlchemy for the running system, and SQLite for tests
- APScheduler for the daily fetch and the startup catch-up
- pytest, with fake sources and a fake AI service so tests never call live APIs

Fetching papers and calling the AI provider are the only steps that need the internet. The API, the client, and the database run on a local machine.

## How to run locally

You need Git and Python 3.12 or newer. No database server is needed with SQLite.

1. Get the code.

   ```bash
   git clone https://github.com/Samidev-ux/PaperPulse.git
   cd PaperPulse
   ```

2. Create a virtual environment and install.

   ```bash
   python -m venv .venv
   .venv\Scripts\activate          # Windows; macOS or Linux: source .venv/bin/activate
   pip install -e ".[dev]"
   copy .env.example .env          # Windows; macOS or Linux: cp .env.example .env
   ```

3. Edit `.env` and set these three values:

   ```
   DATABASE_URL=sqlite:///./paperpulse.db
   JWT_SECRET=any-long-random-text-of-32-characters-or-more
   SEED_ADMIN_PASSWORD=choose-your-own-Passw0rd!
   ```

   To use PostgreSQL instead, create a database and put its URL in `DATABASE_URL`.

4. Create the tables, the first admin, the sources and the categories.

   ```bash
   alembic upgrade head
   python -m scripts.seed
   ```

5. Start the server.

   ```bash
   uvicorn server.main:create_app --factory
   ```

6. In a second terminal, activate the environment again and start the client.

   ```bash
   python -m client
   ```

Email alerts go to an SMTP server on `localhost:1025`. To see them, run [MailHog](https://github.com/mailhog/MailHog) and open http://localhost:8025. Without it, alerts still show in the client and the email is retried later.

Log in as admin with `admin@example.com` and the password you set, or sign up as a new user.

### Demo without internet

After step 4, run `python -m scripts.seed_demo` to add made-up sample papers, and set `SCHEDULER_ENABLED=false` in `.env`. Then start the server and client as above.

API documentation is at http://localhost:8000/docs while the server runs.

The server needs the internet and starts fetching papers as soon as it starts. Without a Semantic Scholar API key, citation lookups may be rate limited; missing counts are filled in on later runs.

## Development

```bash
pytest                            # unit, API and system tests (no network needed)
pytest --cov=server --cov=client   # with a coverage report
ruff check . && ruff format --check .
pre-commit install                 # run the checks on every commit
mypy server client scripts tests
```

| Folder | Holds |
| --- | --- |
| `server/ai` | The AI interface, HuggingFace adapter, prompts and fallback |
| `server/api` | Routers, request and response schemas, dependencies, error handlers |
| `server/jobs` | The fetch scheduler |
| `server/notifications` | Alert channels: console and email |
| `server/services` | Business logic: auth, sources, categories, fetching, categorisation |
| `server/repositories` | Database access only |
| `server/models` | SQLAlchemy tables |
| `server/sources` | External APIs: the HTTP wrapper, arXiv, Semantic Scholar |
| `server/domain` | Enums, business rules and domain errors |
| `server/core` | Settings, database, security, logging, clock |
| `client` | Console menus and the API client |
| `docs` | Design notes |
| `scripts` | Seed script |
| `migrations` | Alembic migrations |
| `tests` | Unit tests and API tests |

## Working on a change

Keep `main` and `dev` as they are. Make the change on a new branch, then open a pull request into `dev`.
