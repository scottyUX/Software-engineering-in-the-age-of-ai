# Quickstart Validation Guide: Quote of the Day

**Feature**: `001-quote-of-the-day` | **Date**: 2026-12-16

## Prerequisites

- Modern evergreen web browser (Chrome, Safari, Firefox, or Edge)
- `python3` (for static local HTTP serving)
- Optional CLI unit test runtime: macOS `jsc` (`/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc`) or `node` (v18+)

## 1. Run Automated Unit Tests

From the `spec-kit-week2/` directory:

- **Using macOS JavaScriptCore (`jsc`)**:
  ```bash
  /System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc tests/run-jsc.js
  ```
- **Using Node.js (if installed)**:
  ```bash
  node --test tests/quote-logic.test.js
  ```
- **Using the in-browser test page**:
  Start the static server (Step 2) and open `http://127.0.0.1:8000/tests/test.html` to verify all unit assertions pass in-browser.

**Expected outcome**: All unit test cases pass (`0` failures), verifying random selection, repeat-avoidance, favorite toggling/deduplication, stale ID filtering, and `localStorage` error/corruption recovery (per [data-model.md](./data-model.md) and [ui-and-storage-contract.md](./contracts/ui-and-storage-contract.md)).

## 2. Serve the Application Locally

From `spec-kit-week2/`:

```bash
python3 -m http.server 8000
```

Then open `http://127.0.0.1:8000/` (or open `index.html` directly in a browser).

## 3. End-to-End Browser Validation Scenarios

1. **Initial Quote Load (US1 / SC-001)**:
   - Open `http://127.0.0.1:8000/`.
   - Confirm a non-empty quote and author appear immediately with zero console errors.
2. **New Quote Interaction (US1 / SC-002)**:
   - Click **New quote** at least 5 times.
   - Confirm a different quote replaces the previous quote on every click (never repeating consecutively).
3. **Favorite Toggle & State Sync (US2 / SC-003)**:
   - Click the favorite button; confirm `aria-pressed="true"`, active visual state, and appearance of the quote in the **Favorites** list.
   - Click **New quote**; confirm the favorite button resets to `aria-pressed="false"` for a non-favorited quote while the saved quote remains in the **Favorites** list.
   - Click the favorite button again on a favorited quote; confirm it unmarks and disappears from **Favorites**.
4. **Reload Persistence (US3 / SC-004)**:
   - Mark 2 quotes as favorites and reload the page (`Cmd+R` / `F5`).
   - Confirm both quotes remain in **Favorites** (`quote-of-the-day:favorites:v1` in `localStorage`) and that cycling back to either quote displays its favorite button as active.
5. **Remove from Favorites & Empty State (US3)**:
   - Remove each quote using its remove button in the **Favorites** list.
   - Confirm the empty-state message appears, the main quote card updates if the removed quote was active, and the empty state persists after reload.
6. **Responsive & Keyboard Accessibility Check (SC-005)**:
   - Tab through all controls and activate buttons via `Enter`/`Space`; verify visible focus outlines.
   - Resize viewport to `320px` width and `1280px` width; verify readable text and zero horizontal overflow.
