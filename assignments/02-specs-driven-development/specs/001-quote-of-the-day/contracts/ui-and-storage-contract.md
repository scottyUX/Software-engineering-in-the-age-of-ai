# UI & Storage Contracts: Quote of the Day

**Feature**: `001-quote-of-the-day` | **Date**: 2026-12-16

This application has no backend API. Its external contracts are the browser UI contract (controls, DOM semantics, and user-visible behaviors) and the `localStorage` persistence schema.

## 1. Pure Logic Module Contract (`js/quote-logic.js`)

All pure functions are exposed on `globalThis.QuoteApp.logic` (and via `module.exports` in CommonJS environments) with no direct DOM side effects:

| Function | Signature | Behavior |
|----------|-----------|----------|
| `pickRandomQuote` | `(quotes, currentQuoteId, rng?) => Quote \| null` | Returns a random quote from `quotes`. Excludes `currentQuoteId` whenever `quotes.length >= 2`. Returns `quotes[0]` if `quotes.length === 1`, or `null` if empty. |
| `isFavorite` | `(favoriteIds, quoteId) => boolean` | Returns `true` if `quoteId` is in `favoriteIds`. |
| `toggleFavorite` | `(favoriteIds, quoteId) => string[]` | Returns a new deduplicated array with `quoteId` added if absent, or removed if present. |
| `removeFavorite` | `(favoriteIds, quoteId) => string[]` | Returns a new array excluding `quoteId`. |
| `getFavoriteQuotes` | `(quotes, favoriteIds) => Quote[]` | Resolves `favoriteIds` against `quotes`, preserving order and silently ignoring stale/unknown IDs. |
| `loadFavorites` | `(storage, validQuoteIds, storageKey?) => string[]` | Reads JSON array from `storage.getItem(key)`, filters to valid deduplicated string IDs, and returns `[]` on missing, invalid, or throwing storage. |
| `saveFavorites` | `(storage, favoriteIds, storageKey?) => boolean` | Writes deduplicated `favoriteIds` JSON string via `storage.setItem(key)` inside `try/catch`; returns `true` on success and `false` if storage fails. |

## 2. Browser Storage Contract (`localStorage`)

- **Key**: `quote-of-the-day:favorites:v1`
- **Format**: JSON-encoded array of unique quote ID strings, e.g. `["q-02", "q-07"]`
- **Fault Tolerance**:
  - Missing key (`null`) -> `[]`
  - Invalid JSON (e.g. `"{bad"`) -> `[]`
  - Non-array JSON (e.g. `{"a":1}` or `123`) -> `[]`
  - Array with non-string items or unknown IDs -> filtered to valid known `Quote.id` values, deduplicated
  - Storage throwing `SecurityError` or `QuotaExceededError` -> caught; app continues functioning in memory

## 3. UI & Accessibility Contract (`index.html` + `js/app.js`)

| UI Element | Semantic Element & Attributes | Contracted Behavior |
|------------|-------------------------------|---------------------|
| Main landmark | `<main>` | Contains page heading (`<h1>`), active quote card, and favorites section |
| Active quote region | `<section aria-labelledby="quote-heading">` with `<figure>` / `<blockquote>` / `<figcaption><cite>` and `aria-live="polite"` on the quote container | Displays quote text and author via `textContent` (never `innerHTML`) on load and every update |
| New quote button | `<button type="button" id="new-quote-btn">New quote</button>` | Selects a different random quote (`FR-004`) and updates card + favorite toggle state |
| Favorite toggle button | `<button type="button" id="favorite-btn" aria-pressed="false\|true">` | Toggles current quote favorite status, updates `aria-pressed` and visible label (e.g., `"Favorite"` / `"Favorited"`), persists to `localStorage`, and refreshes favorites list |
| Favorites section | `<section aria-labelledby="favorites-heading">` | Renders `<ul id="favorites-list">` when favorites exist, or `<p id="favorites-empty">` empty-state message when empty |
| Remove favorite button (per saved item) | `<button type="button" aria-label="Remove quote by <author> from favorites">` | Removes that quote from persisted favorites and synchronizes `#favorite-btn` if it matches the currently displayed quote |
