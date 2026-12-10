# Testing Guidelines

These rules apply when writing or modifying tests:

- **Test through the public API:** Use FastAPI's `TestClient` against HTTP endpoints (`POST /shorten`, `GET /{code}`, etc.) rather than calling internal helpers or querying SQLite directly in assertions.
- **Cover success and failure:** Every feature must have at least one test for the happy path and at least one test for invalid input, missing resources, or edge cases.
- **Keep tests independent:** Tests must not depend on execution order or state left behind by previous tests (use unique inputs or isolate database state per test).
- **Assert behavior, not internals:** Verify HTTP status codes, response JSON shape/values, and redirect headers rather than private implementation details or exact SQLite row IDs.
