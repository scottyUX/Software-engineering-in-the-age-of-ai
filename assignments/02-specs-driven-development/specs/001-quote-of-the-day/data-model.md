# Data Model: Quote of the Day

**Feature**: `001-quote-of-the-day` | **Date**: 2026-12-16

## Entities

### 1. Quote

Represents an immutable built-in quote item curated in `js/quotes.js`.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | `string` | Required, non-empty, unique across `QUOTES` (e.g., `"q-01"`) | Stable identifier used for repeat avoidance and favorite persistence |
| `text` | `string` | Required, non-empty trimmed string | The quote body displayed in `<blockquote>` |
| `author` | `string` | Required, non-empty trimmed string | Attribution displayed in `<cite>` |

**Validation Rules**:
- Built-in collection (`QUOTES`) MUST contain at least 10 distinct `Quote` entries (FR-001).
- Every `id` MUST be unique so favoriting and repeat-exclusion match unambiguously.

### 2. FavoriteCollection (Persisted State)

Represents the user's saved favorite quote IDs persisted in `localStorage` under key `quote-of-the-day:favorites:v1`.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| Stored value | `string[]` (JSON array) | Unique strings; each string MUST match an existing `Quote.id` | Ordered list of favorited quote IDs (preservation of add order or deterministic display order) |

**Validation & Recovery Rules**:
- On load:
  - If `localStorage` throws or returns `null`, default to `[]`.
  - If `JSON.parse` throws or parsed value is not an `Array`, default to `[]`.
  - Filter items to `typeof item === "string"` that exist in the built-in `QUOTES` ID set, deduplicating while preserving first-seen order.
- On save:
  - Deduplicate IDs before `JSON.stringify` and wrap `localStorage.setItem` in `try/catch` so storage failures never interrupt in-session behavior.

### 3. AppState (In-Memory Runtime State)

Ephemeral UI/session state maintained by `js/app.js` during a page visit.

| Field | Type | Initial Value | Description |
|-------|------|---------------|-------------|
| `currentQuoteId` | `string \| null` | ID of initial random quote | Currently displayed quote in the main quote card |
| `favoriteIds` | `string[]` | Loaded from `FavoriteCollection` | Authoritative list of favorited quote IDs for the current session |

## State Transitions

1. **Page Load (`init`)**:
   - `favoriteIds` <- `loadFavorites(storage, validIds)`
   - `currentQuote` <- `pickRandomQuote(QUOTES, null, rng)`
   - Render main quote card (with `isFavorite(favoriteIds, currentQuote.id)`) and saved favorites section.
2. **Click "New quote"**:
   - `nextQuote` <- `pickRandomQuote(QUOTES, currentQuoteId, rng)` (guaranteed `nextQuote.id !== currentQuoteId` when `QUOTES.length >= 2`).
   - Update `currentQuoteId` <- `nextQuote.id`.
   - Re-render main quote card and update favorite toggle state (`aria-pressed` and label).
3. **Toggle Favorite on Active Quote**:
   - `favoriteIds` <- `toggleFavorite(favoriteIds, currentQuoteId)` (adds if absent, removes if present; never duplicates).
   - `saveFavorites(storage, favoriteIds)` (best-effort `try/catch`).
   - Re-render favorite toggle state on main quote card and saved favorites list.
4. **Remove Favorite from Favorites List**:
   - `favoriteIds` <- `removeFavorite(favoriteIds, targetQuoteId)`.
   - `saveFavorites(storage, favoriteIds)`.
   - Re-render saved favorites list; if `targetQuoteId === currentQuoteId`, also update main quote card's favorite toggle state.
