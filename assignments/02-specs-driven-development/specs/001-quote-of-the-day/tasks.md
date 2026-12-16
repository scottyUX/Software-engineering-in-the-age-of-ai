# Tasks: Quote of the Day

**Input**: Design documents from `specs/001-quote-of-the-day/`
**Prerequisites**: [plan.md](./plan.md) (required), [spec.md](./spec.md) (required), [research.md](./research.md), [data-model.md](./data-model.md), [ui-and-storage-contract.md](./contracts/ui-and-storage-contract.md), [quickstart.md](./quickstart.md), [constitution.md](../../.specify/memory/constitution.md)

**Tests**: Unit tests and browser verification tasks are included per [constitution.md](../../.specify/memory/constitution.md) Principle III and [quickstart.md](./quickstart.md). Write unit tests first and verify they fail before implementing each story's pure logic.

**Organization**: Tasks are grouped by implementation phase and prioritized user story (`US1`, `US2`, `US3`) so each story can be implemented and verified as an independent increment.

## Format: `[ID] [P?] [Story?] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story label (`[US1]`, `[US2]`, `[US3]`) for user story phases only
- Exact file paths are relative to the project root (`spec-kit-week2/`)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Initialize static web project files and zero-dependency test harnesses per [plan.md](./plan.md).

- [ ] T001 Create project directories `js/` and `tests/` at repository root per `specs/001-quote-of-the-day/plan.md`
- [ ] T002 [P] Create semantic HTML5 entry document skeleton (`<main>`, active quote section, favorites section, and `<script defer>` tags with no inline scripts/styles) in `index.html` per `specs/001-quote-of-the-day/contracts/ui-and-storage-contract.md`
- [ ] T003 [P] Create base CSS custom properties (colors, spacing, typography), centered layout (`max-width: 42rem`), and `:focus-visible` defaults in `styles.css`
- [ ] T004 [P] Create zero-dependency test harness scaffolding (`tests/run-jsc.js` for macOS JavaScriptCore, `tests/test.html` for browser execution, and `tests/quote-logic.test.js` compatible with `node --test`) per `specs/001-quote-of-the-day/research.md`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish the built-in quote dataset, pure logic module boundary, and runtime state bootstrapper required by all user stories.

**⚠️ CRITICAL**: No user story phase can begin until this phase is complete.

- [ ] T005 Implement built-in `QUOTES` dataset (>=12 curated quotes satisfying `Quote.id`, `Quote.text`, and `Quote.author` constraints in `specs/001-quote-of-the-day/data-model.md`) with `globalThis.QuoteApp` and CommonJS exports in `js/quotes.js` (depends on T001)
- [ ] T006 Create pure logic module namespace scaffold (`globalThis.QuoteApp.logic` and CommonJS export) and `STORAGE_KEY` constant (`quote-of-the-day:favorites:v1`) in `js/quote-logic.js` (depends on T001)
- [ ] T007 [P] Create `AppState` initialization skeleton (`AppState.currentQuoteId` and `AppState.favoriteIds` per `specs/001-quote-of-the-day/data-model.md`) wired to `DOMContentLoaded` in `js/app.js` (depends on T001, T002)

**Checkpoint**: Foundation ready — user story phases can now proceed in priority order.

---

## Phase 3: User Story 1 - View a Random Quote and Request Another (Priority: P1) 🎯 MVP

**Goal**: Display one random quote (text and author) on initial load and replace it with a different quote whenever the user activates `"New quote"`.

**Independent Test**: Load `index.html` and confirm a quote and author appear immediately; click `"New quote"` repeatedly and verify a different quote is shown on every click with zero consecutive repeats and zero console errors.

### Tests for User Story 1

> **NOTE: Write these tests FIRST and verify they fail before implementing `pickRandomQuote`.**

- [ ] T008 [US1] Write unit tests for `QUOTES` dataset invariants (`Quote.id`, `Quote.text`, `Quote.author` per `specs/001-quote-of-the-day/data-model.md`) and `pickRandomQuote` (initial pick, repeat avoidance for 2+ quotes, single-quote fallback, empty list, injectable `rng`) in `tests/quote-logic.test.js` (depends on T004, T005, T006)

### Implementation for User Story 1

- [ ] T009 [US1] Implement `pickRandomQuote(quotes, currentQuoteId, rng)` in `js/quote-logic.js` per `specs/001-quote-of-the-day/contracts/ui-and-storage-contract.md` (depends on T006, T008)
- [ ] T010 [US1] Implement initial random quote selection (`AppState.currentQuoteId` per `specs/001-quote-of-the-day/data-model.md`), `textContent`-only rendering into `<blockquote>` and `<cite>` inside an `aria-live="polite"` region, and `#new-quote-btn` click handling in `js/app.js` (depends on T002, T005, T007, T009)
- [ ] T011 [P] [US1] Style the main quote card, quote/author typography, and `#new-quote-btn` interactive states for 320px+ viewports in `styles.css` (depends on T003)
- [ ] T012 [US1] Run `tests/run-jsc.js` and `tests/test.html` to verify US1 unit tests pass, then validate initial load and `"New quote"` repeat-avoidance scenarios in browser per `specs/001-quote-of-the-day/quickstart.md` (depends on T009, T010, T011)

**Checkpoint**: User Story 1 (MVP) is complete and independently verifiable.

---

## Phase 4: User Story 2 - Mark and Unmark Quotes as Favorites (Priority: P2)

**Goal**: Let users mark or unmark the active quote as a favorite and keep the favorite toggle synchronized when navigating to other quotes.

**Independent Test**: Toggle favorite on the displayed quote and verify its visual state and `aria-pressed` attribute update immediately; toggle again to unmark; click `"New quote"` and verify the toggle reflects the newly displayed quote's favorite state.

### Tests for User Story 2

> **NOTE: Write these tests FIRST and verify they fail before implementing favorite state helpers.**

- [ ] T013 [US2] Add unit tests for `isFavorite`, `toggleFavorite`, and `removeFavorite` (adding, removing, deduplicating, preserving immutability) in `tests/quote-logic.test.js` (depends on T008)

### Implementation for User Story 2

- [ ] T014 [US2] Implement `isFavorite`, `toggleFavorite`, and `removeFavorite` in `js/quote-logic.js` per `specs/001-quote-of-the-day/contracts/ui-and-storage-contract.md` (depends on T013)
- [ ] T015 [US2] Wire `#favorite-btn` click handling, `AppState.favoriteIds` (`specs/001-quote-of-the-day/data-model.md`) updates, `aria-pressed` state, and button label synchronization across toggle and `"New quote"` actions in `js/app.js` (depends on T010, T014)
- [ ] T016 [P] [US2] Style `#favorite-btn` default, active (`aria-pressed="true"`), hover, and `:focus-visible` states in `styles.css` (depends on T011)
- [ ] T017 [US2] Run US1 + US2 unit tests via `tests/run-jsc.js` and verify favorite toggle and quote-switching state sync in browser per `specs/001-quote-of-the-day/quickstart.md` (depends on T015, T016)

**Checkpoint**: User Stories 1 and 2 both work independently and pass all tests.

---

## Phase 5: User Story 3 - Persist and Manage Saved Favorites Across Reloads (Priority: P3)

**Goal**: Persist favorites in `localStorage` across page reloads, display a saved favorites list (with empty state), and allow direct removal synchronized with the main quote card.

**Independent Test**: Mark two quotes as favorites, reload the page, confirm both appear in `#favorites-list` and show as favorited when displayed in the main quote card; remove them and confirm the empty state appears and persists across reload.

### Tests for User Story 3

> **NOTE: Write these tests FIRST and verify they fail before implementing persistence helpers.**

- [ ] T018 [US3] Add unit tests for `loadFavorites`, `saveFavorites`, and `getFavoriteQuotes` (valid JSON round-trip, missing key, malformed JSON, non-array payload, stale/unknown ID filtering, deduplication, and throwing storage fallback) in `tests/quote-logic.test.js` (depends on T013)

### Implementation for User Story 3

- [ ] T019 [US3] Implement `loadFavorites`, `saveFavorites`, and `getFavoriteQuotes` in `js/quote-logic.js` enforcing `FavoriteCollection.Stored value` validation and `try/catch` fault tolerance per `specs/001-quote-of-the-day/data-model.md` and `specs/001-quote-of-the-day/contracts/ui-and-storage-contract.md` (depends on T018)
- [ ] T020 [US3] Integrate `loadFavorites` on startup, `saveFavorites` on favorite changes, `#favorites-list` `textContent` rendering, `#favorites-empty` empty-state display, and per-item remove buttons (`aria-label`) synchronized with `#favorite-btn` in `js/app.js` (depends on T015, T019)
- [ ] T021 [P] [US3] Style `#favorites-list`, saved quote items, remove-favorite buttons, and `#favorites-empty` message across mobile and desktop viewports in `styles.css` (depends on T016)
- [ ] T022 [US3] Run full unit tests via `tests/run-jsc.js` and `tests/test.html`, and verify reload persistence, empty state, and remove-favorite synchronization in browser per `specs/001-quote-of-the-day/quickstart.md` (depends on T020, T021)

**Checkpoint**: All three user stories are complete, persisted, and independently verifiable.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Final constitution compliance review, accessibility/responsive verification, and end-to-end validation.

- [ ] T023 [P] Audit `index.html`, `styles.css`, `js/quotes.js`, `js/quote-logic.js`, and `js/app.js` against `.specify/memory/constitution.md` (no `innerHTML`, no inline `<script>`/`style`, no unused CSS/variables, no leftover `console.log`, concise shallow functions)
- [ ] T024 [P] Verify keyboard-only navigation (`Tab`, `Enter`, `Space`), ARIA semantics (`aria-pressed`, `aria-live`, `aria-label`), and responsive layout without horizontal overflow at `320px` and `1280px` widths in `index.html` and `styles.css`
- [ ] T025 Run complete automated test suite (`tests/run-jsc.js`, `tests/test.html`, and `node --test tests/quote-logic.test.js` if Node is available) and execute all 6 browser validation scenarios in `specs/001-quote-of-the-day/quickstart.md` with zero console errors (depends on T022, T023, T024)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: No dependencies — start immediately.
- **Phase 2 (Foundational)**: Depends on Phase 1 (`T001`–`T002`) — blocks all user story phases.
- **Phase 3 (US1 - P1)**: Depends on Phase 2 (`T005`, `T006`, `T007`) and Setup (`T002`, `T003`, `T004`).
- **Phase 4 (US2 - P2)**: Depends on US1 (`T008`, `T010`, `T011`) for shared file integration in `tests/quote-logic.test.js`, `js/app.js`, and `styles.css`.
- **Phase 5 (US3 - P3)**: Depends on US2 (`T013`, `T015`, `T016`) for shared file integration in `tests/quote-logic.test.js`, `js/app.js`, and `styles.css`.
- **Phase 6 (Polish)**: Depends on completion of US1, US2, and US3 (`T022`).

### Within Each User Story

1. Write story unit tests in `tests/quote-logic.test.js` and verify they fail.
2. Implement pure logic functions in `js/quote-logic.js`.
3. Wire DOM rendering and events in `js/app.js` (in parallel with CSS styling in `styles.css` where marked `[P]`).
4. Run unit tests and browser verification for that story before advancing.

---

## Parallel Opportunities

- **Phase 1**: `T002` (`index.html`), `T003` (`styles.css`), and `T004` (`tests/`) can run in parallel after `T001`.
- **Phase 2**: `T005` (`js/quotes.js`), `T006` (`js/quote-logic.js`), and `T007` (`js/app.js`) modify separate files (`T007` waits for `T002`).
- **Phase 3 (US1)**: `T011` (`styles.css`) can run in parallel with `T009`–`T010` (`js/quote-logic.js` / `js/app.js`).
- **Phase 4 (US2)**: `T016` (`styles.css`) can run in parallel with `T014`–`T015`.
- **Phase 5 (US3)**: `T021` (`styles.css`) can run in parallel with `T019`–`T020`.
- **Phase 6 (Polish)**: `T023` and `T024` can run in parallel before final validation `T025`.

### Parallel Example: Setup + US1 Styling

```text
# After T001:
Parallel: T002 (index.html) | T003 (styles.css) | T004 (tests/ harnesses)

# During User Story 1:
Sequential JS path: T008 (tests) -> T009 (js/quote-logic.js) -> T010 (js/app.js)
Parallel CSS path:  T011 (styles.css)
Join at:            T012 (US1 verification)
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational).
2. Complete Phase 3 (User Story 1: `T008`–`T012`).
3. **STOP and VALIDATE**: Confirm unit tests and browser checks pass for random quote display and `"New quote"` repeat avoidance.

### Incremental Delivery

1. Setup + Foundational (`T001`–`T007`) -> Core files and built-in quotes ready.
2. Add User Story 1 (`T008`–`T012`) -> Deliverable MVP (random quote + `"New quote"`).
3. Add User Story 2 (`T013`–`T017`) -> In-session favorite toggling and state sync.
4. Add User Story 3 (`T018`–`T022`) -> `localStorage` persistence, favorites list, empty state, and direct removal.
5. Complete Phase 6 (`T023`–`T025`) -> Full constitution, accessibility, responsive, and quickstart sign-off.
