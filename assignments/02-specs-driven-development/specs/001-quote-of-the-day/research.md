# Research & Technical Decisions: Quote of the Day

**Feature**: `001-quote-of-the-day` | **Date**: 2026-12-16

## 1. Script Loading & Module Compatibility (Plain JS Without Build Tools)

- **Decision**: Organize JavaScript into small, focused files (`js/quotes.js`, `js/quote-logic.js`, `js/app.js`) loaded via `<script defer>` under a single namespace (`window.QuoteApp`), with an optional CommonJS export guard (`if (typeof module !== "undefined" && module.exports)`) in pure data/logic files.
- **Rationale**:
  - Works seamlessly both over a local static HTTP server (`python3 -m http.server`) and when opened directly via `file://` (whereas `<script type="module">` triggers browser CORS restrictions over `file://`).
  - Keeps pure data and logic decoupled from DOM code (`js/app.js`) per Constitution Principle II, while allowing the exact same files to be tested in `node`, macOS `jsc`, or an in-browser test page without a bundler or transpiler.
- **Alternatives Considered**:
  - Native ES modules (`<script type="module">`): Cleaner syntax in HTTP environments, but fails when opened directly via `file://`, which is common for simple plain HTML/CSS/JS apps.
  - Single monolithic `app.js` file: Simpler file count, but mixes data, pure state logic, and DOM manipulation, making unit testing harder.

## 2. Deterministic Quote Selection (Avoiding Consecutive Repeats)

- **Decision**: Implement `pickRandomQuote(quotes, currentQuoteId, rng = Math.random)` in `js/quote-logic.js`. When `quotes.length >= 2`, filter candidates to exclude `currentQuoteId` before selecting an index via `Math.floor(rng() * candidates.length)`. When `quotes.length === 1`, return the single quote; when empty, return `null`.
- **Rationale**:
  - Guarantees FR-004 (no consecutive repeat on "New quote" when 2+ quotes exist) while preserving uniform randomness over the remaining quotes.
  - Injecting `rng` makes selection 100% deterministic in automated unit tests (Constitution Principle III).
- **Alternatives Considered**:
  - Retry loop (`while (next.id === current.id)`): Non-deterministic iteration count in tests and fragile if quotes contain duplicate IDs.
  - Shuffled deck iterator: Slightly more stateful to persist/reset; unnecessary complexity for a small built-in quote list.

## 3. `localStorage` Persistence & Error Resilience

- **Decision**: Store favorite quote IDs as a JSON array of unique strings under a dedicated key (`quote-of-the-day:favorites:v1`). Wrap all `storage.getItem` / `storage.setItem` and `JSON.parse` calls in `try/catch`, filter parsed entries to strings that match valid IDs in the built-in quote list, and deduplicate with a `Set`.
- **Rationale**:
  - Satisfies FR-007, FR-010, and the Constitution Persistence Contract: corrupted JSON, non-array values, stale quote IDs, or disabled `localStorage` (e.g., restricted privacy mode or `QuotaExceededError`) fall back cleanly to an empty array and in-memory state without uncaught exceptions.
  - Accepting a `storage` dependency parameter in persistence helpers lets unit tests simulate unavailable or throwing storage without browser APIs.
- **Alternatives Considered**:
  - Storing full quote objects in `localStorage`: Risks stale quote text/author mismatches if built-in quotes are edited, and complicates deduplication.
  - Cookies or `IndexedDB`: Cookies add unnecessary size/parsing overhead; `IndexedDB` is async and overkill for a small list of string IDs.

## 4. Accessibility & Responsive UI Architecture

- **Decision**:
  - Use semantic HTML5 landmarks and elements: `<main>`, `<section>`, `<figure>` / `<blockquote>` / `<figcaption>` (with `<cite>` for author), and `<ul role="list">` for saved favorites.
  - Use explicit `<button type="button">` controls: `"New quote"`, a favorite toggle button with `aria-pressed="true|false"` and descriptive label, and per-item remove buttons in the favorites list with quote-specific accessible names (`aria-label`).
  - Wrap the active quote region with `aria-live="polite"` so screen readers announce updated quotes cleanly without interrupting user navigation.
  - Use CSS custom properties (`--bg`, `--surface`, `--text`, `--accent`, `--border`, etc.), `rem` typography, centered single-column layout (`max-width: 42rem`), and visible `:focus-visible` outlines so 320px mobile through desktop viewports work with zero horizontal overflow.
- **Rationale**: Satisfies FR-005, FR-011, SC-005, and Constitution Principle IV using standard HTML and CSS with no third-party UI libraries.
- **Alternatives Considered**:
  - Icon-only favorite button without `aria-pressed` or clear label: Poor screen-reader clarity and harder to inspect in automated checks.

## 5. Zero-Dependency Testing Strategy (Environment Finding)

- **Finding**: In the current environment, `Python 3.11.0` and macOS JavaScriptCore (`/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc`) are available, while `node` / `npm` are not installed on `PATH`.
- **Decision**: Write a zero-dependency unit test suite (`tests/quote-logic.test.js`) using a tiny built-in `assert` helper that runs identically under:
  1. `node --test` / `node tests/quote-logic.test.js` (when Node is installed, matching Constitution Principle III),
  2. macOS `jsc` via a tiny loader (`tests/run-jsc.js`), and
  3. An in-browser test runner (`tests/test.html`) served via `python3 -m http.server`.
- **Rationale**: Ensures pure logic and persistence edge cases are always automatically testable right now in this environment (via `jsc` and browser) as well as in standard Node environments, with zero third-party packages.
- **Alternatives Considered**:
  - Requiring `npm install` (Jest/Vitest/Playwright): Violates Constitution Principle I (zero dependencies) and fails in environments without Node/npm.
