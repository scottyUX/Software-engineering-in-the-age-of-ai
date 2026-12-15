---
paths:
  - "test_*.py"
  - "**/test_*.py"
---

# Testing Guidelines

- Test application behavior through the public FastAPI API.
- Use FastAPI TestClient for HTTP requests.
- Cover successful behavior and at least one failure or edge case.
- Keep tests independent of execution order.
- Use isolated test data to prevent interference between tests.
- Assert HTTP status codes, response bodies, and headers.
- Avoid assertions about private implementation details.
- Preserve existing regression tests.
- Run the full pytest suite after changes.
