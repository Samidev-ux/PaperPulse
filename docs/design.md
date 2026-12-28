# Design notes

## Layers

`api` (HTTP) calls `services` (business rules), which call `repositories` (database only).
`domain` holds enums, rules and errors and depends on nothing else.
External systems sit behind interfaces: `PaperSource`, `CitationLookup`, `IAIService`
and `INotificationChannel`. A new source, model or channel is a new class plus one line of wiring.

## Fetch reliability

- One fetch at a time, across processes: a single lock row, taken with one `UPDATE` and renewed
  by a heartbeat while the fetch runs. A dead process stops renewing, so the lock frees itself.
- Each page and its checkpoint are committed together, so a restart carries on from there.
- The unique arXiv ID makes saving the same paper twice harmless.
- The window moves only when a category finishes with nothing skipped. It overlaps by 4 days
  because arXiv lists papers after their submission date.
- A source that fails 5 runs in a row is paused for 6 hours.

## AI

AI writes summaries and picks a category only when the rules cannot. Its answers are validated;
anything unusable falls back to rules. Calls are limited per run.

## Ranking and lookups

- Sort orders, including the relevance score, are computed by the database.
- Citations use Semantic Scholar's batch endpoint, and the longest-unchecked counts are refreshed.
- Summaries written by rules are redone by AI on later runs.

## Email

Alerts are emailed only to verified addresses. SMTP login and STARTTLS are optional settings.

## Web frontend

- `web/src/api` is the only code that calls the server; `types.ts` mirrors the server's schemas.
- Pages compose small components; `useAsync` loads data and `useAction` runs changes.
- The server serves the built app, so there is one address and no cross-origin setup.
- The login token is kept in `sessionStorage` and ends with the tab.

## Security

- Passwords and email codes are hashed. Source API keys are encrypted with a key derived from
  `JWT_SECRET`; after changing that secret, enter the keys again.
- Five wrong passwords in a row lock an account for 15 minutes. The trade-off: someone who knows
  an email address can lock that account for that long.
