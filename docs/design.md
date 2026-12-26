# Design notes

## Layers

`api` (HTTP) calls `services` (business rules), which call `repositories` (database only).
`domain` holds enums, rules and errors and depends on nothing else.
External systems sit behind interfaces: `PaperSource`, `CitationLookup`, `IAIService`
and `INotificationChannel`. A new source, model or channel is a new class plus one line of wiring.

## Fetch reliability

- One fetch at a time: a single lock row, taken with one `UPDATE`, renewed before each page.
- Each page and its checkpoint are committed together, so a restart carries on from there.
- The unique arXiv ID makes saving the same paper twice harmless.
- The window moves only when a category finishes with nothing skipped. It overlaps by 4 days
  because arXiv lists papers after their submission date.
- A source that fails 5 runs in a row is paused for 6 hours.

## AI

AI writes summaries and picks a category only when the rules cannot. Its answers are validated;
anything unusable falls back to rules. Calls are limited per run.

## Trade-offs

- Sorting ranks all matches in memory: simple, and enough for thousands of papers.
- One server process is assumed; startup recovery releases the fetch lock.
- Email addresses are not verified and SMTP has no login, so it is meant for a local mail server.
