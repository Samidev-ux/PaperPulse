# PaperPulse

PaperPulse is a local client–server system that collects new research papers every day and gives engineers and students one place to browse, search, save, and track them.

New work in AI and machine learning is spread across several sites, and hundreds of papers appear every day. Checking those sites by hand does not scale, the same paper is easy to save twice, and browser bookmarks do not record reading progress or warn you when a topic you follow is published. PaperPulse keeps one stored copy of each paper and serves every screen from that database.

## How it works

The server fetches papers from public research APIs on a schedule. arXiv supplies the papers. Semantic Scholar supplies citation counts. Each new paper is given a category, stored in PostgreSQL, and matched against the alerts people have set. A background scheduler runs the daily fetch while the API keeps answering requests, and the server also runs a catch-up fetch each time it starts. Only one fetch runs at a time, and an interrupted fetch resumes from its checkpoint. An admin can also start a fetch by hand.

The client is a console application. People register, log in, and then browse, search, react, keep a reading list, and manage alerts. The client always reads stored data. It never calls arXiv or Semantic Scholar itself.

The database is the single source of truth. A paper that already exists is skipped, so the same work is not stored twice. A failed fetch does not move the window forward, so the next run retries the papers it missed.

## What you can do

- Browse papers published today, or in a date range, and filter them by category.
- Search titles and abstracts by keyword, with the same date and category filters, and sort by likes, citations, or date.
- Like or dislike a paper. Each person has one reaction per paper, and a new reaction replaces the old one.
- Save a paper to a reading list and move it through Unread, Reading, and Done.
- Turn on alerts for categories and for keywords such as RAG or LLM agents. Alerts show up in the app and are sent by email. Each person is notified once per paper.
- As an admin, view sources and their last status, update API keys, turn a source on or off, add categories, start a fetch, and read the fetch log.

The first admin account is created by a seed script. Everyone else registers as a user.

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

## Getting started

You need Python 3.12 or newer and, for the running system, PostgreSQL.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows; on macOS or Linux: source .venv/bin/activate
pip install -e ".[dev]"
copy .env.example .env            # Windows; on macOS or Linux: cp .env.example .env
```

Edit `.env`: set `DATABASE_URL`, a long random `JWT_SECRET` and `SEED_ADMIN_PASSWORD`. To try it without PostgreSQL, use `DATABASE_URL=sqlite:///./paperpulse.db`.

```bash
alembic upgrade head              # create the tables
python -m scripts.seed            # first admin, sources and starting categories
uvicorn server.main:create_app --factory --reload
```

In a second terminal, start the client:

```bash
python -m client
```

API documentation is at http://localhost:8000/docs while the server runs.

## Development

```bash
pytest                            # tests (no network needed)
ruff check . && ruff format --check .
pre-commit install                 # run the checks on every commit
mypy server client scripts tests
```

| Folder | Holds |
| --- | --- |
| `server/api` | Routers, request and response schemas, dependencies, error handlers |
| `server/jobs` | The fetch scheduler |
| `server/services` | Business logic: auth, sources, categories, fetching, categorisation |
| `server/repositories` | Database access only |
| `server/models` | SQLAlchemy tables |
| `server/sources` | External APIs: the HTTP wrapper, arXiv, Semantic Scholar |
| `server/domain` | Enums, business rules and domain errors |
| `server/core` | Settings, database, security, logging, clock |
| `client` | Console menus and the API client |
| `scripts` | Seed script |
| `migrations` | Alembic migrations |
| `tests` | Unit tests and API tests |

## Status

Built so far: project setup, registration and login with roles, Admin management of sources and categories, and the fetch pipeline with retries, the daily scheduler, the fetch lock, checkpoints and resume, and category backfill.

Next: browsing, search, ratings and the reading list; then notifications and AI summaries.

The application is built on feature branches and pull requests.
