# Intent

Build and maintain a small, understandable link-shortener API in which agents can make
changes safely.

## Priorities

1. Correct behavior and predictable HTTP status codes.
2. Test isolation: tests must never depend on the repository `links.db`.
3. Minimal changes that satisfy one documented task.
4. Reversible edits with no destructive Git operations.

## API expectations

- `POST /shorten` accepts an HTTP(S) URL and an optional `alias`.
- Custom aliases must be non-empty, contain no `/` or whitespace, and be unique.
- Duplicate aliases return `409`.
- `GET /{code}` redirects with status `307` or returns `404` for unknown codes.

## Definition of done

A change is complete only when it has a failing-test-first commit trail or transcript,
an implementation, focused tests, and passing lint/test hook checks.
