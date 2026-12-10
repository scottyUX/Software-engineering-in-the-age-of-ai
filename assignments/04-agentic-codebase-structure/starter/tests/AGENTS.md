# Testing Guidelines (`tests/`)

These rules apply when adding or modifying tests in `tests/`.

- **Test through the public API:** Use FastAPI `TestClient` against HTTP endpoints (`POST /shorten`, `GET /{code}`, etc.) rather than testing internal helpers or inspecting SQLite tables directly.
- **Cover success and failure cases:** Every feature or change should have tests for the expected happy path and at least one failure or edge case (checking the expected HTTP status code).
- **Keep tests order-independent:** Never hardcode auto-generated short codes or assume a clean database state from earlier tests; capture returned codes dynamically from responses.
- **Assert observable behavior:** Verify HTTP status codes, response JSON structure/values, and redirect headers (`follow_redirects=False` when checking `307` `location`) rather than private implementation details.
- **Verify locally:** Run `pytest` from `starter/` after every test change.
