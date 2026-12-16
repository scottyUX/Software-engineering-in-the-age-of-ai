<!--
Sync Impact Report
- Version change: template (unversioned) -> 1.0.0
- Modified principles:
  - PRINCIPLE_1_NAME -> I. Vanilla Simplicity & Zero-Dependency Architecture
  - PRINCIPLE_2_NAME -> II. Clean Separation of State, Data & DOM
  - PRINCIPLE_3_NAME -> III. Practical Automated & Manual Verification
  - PRINCIPLE_4_NAME -> IV. Accessible, Semantic & Predictable UI
  - PRINCIPLE_5_NAME -> V. Readable, Self-Documenting Code
- Added sections:
  - Technical & Quality Constraints (replaces SECTION_2_NAME)
  - Development Workflow & Quality Gates (replaces SECTION_3_NAME)
- Removed sections: None
- Follow-up TODOs: None
-->

# Quote of the Day Constitution

## Core Principles

### I. Vanilla Simplicity & Zero-Dependency Architecture

The application MUST be built exclusively with standard HTML5, CSS, and vanilla ES6+ JavaScript, with no external runtime frameworks, CSS libraries, build toolchains, or backend services. Markup, presentation, and behavior MUST remain cleanly separated in dedicated files rather than inline `<script>` blocks or inline `style` attributes. Complexity MUST stay proportional to the feature scope (YAGNI): abstractions MUST NOT be introduced unless they eliminate concrete duplication or isolate side effects for testing.

Rationale: A plain, zero-dependency stack eliminates build fragility, keeps the codebase transparent, and allows every line to be inspected and maintained directly in the browser.

### II. Clean Separation of State, Data & DOM

Built-in quote data, quote-selection logic, persistence helpers (`localStorage`), and DOM rendering MUST be separated into small, single-purpose functions with explicit inputs and outputs. Pure logic functions MUST NOT read from or mutate the DOM directly so they can be executed and tested independently of browser layout. Dynamic content MUST be rendered with safe DOM APIs (`textContent`) rather than `innerHTML`, and storage operations MUST wrap `localStorage` access in `try/catch` to handle unavailable or corrupted data gracefully.

Rationale: Decoupling pure application logic from DOM manipulation prevents tangled event handlers, ensures safe rendering, and keeps behavior predictable when storage fails.

### III. Practical Automated & Manual Verification

Every pure state, selection, and persistence function MUST be covered by lightweight, deterministic automated unit tests (runnable with Node's built-in `node --test` runner without third-party test frameworks) covering normal behavior and edge cases such as corrupted `localStorage` payloads, favorite toggling, and avoiding immediate repeat quotes when multiple quotes exist. Randomness and storage dependencies MUST be injectable or isolated so tests remain deterministic. Every user-facing behavior MUST also pass a documented browser smoke check before completion.

Rationale: Fast, zero-dependency tests catch logic and persistence regressions immediately without imposing heavyweight tooling on a small static app.

### IV. Accessible, Semantic & Predictable UI

Markup MUST use semantic HTML5 elements (`<main>`, `<blockquote>`, `<cite>`, `<button>`) with explicit `type="button"` on action buttons and appropriate ARIA attributes (`aria-pressed` on toggle controls, `aria-live="polite"` for updated quote regions). Styling MUST use CSS custom properties for design tokens (colors, spacing, typography), maintain visible `:focus-visible` indicators and accessible contrast, and adapt cleanly across mobile and desktop viewports without horizontal overflow.

Rationale: Semantic structure and tokenized CSS reduce layout defects, support keyboard and assistive-technology users by default, and make visual maintenance straightforward.

### V. Readable, Self-Documenting Code

Identifiers, file names, and CSS classes MUST use clear, domain-accurate names; magic numbers and cryptic abbreviations MUST be avoided. Functions SHOULD stay short with shallow nesting and early returns for guard clauses, and comments MUST explain non-obvious intent or invariants rather than restating the code. Unused variables, dead CSS rules, and leftover `console.log` statements MUST NOT remain in committed code.

Rationale: Clear naming, small functions, and strict hygiene minimize cognitive load for both human reviewers and coding agents.

## Technical & Quality Constraints

- **Execution Environment**: The application MUST run cleanly in modern evergreen browsers when served as static files without requiring a compilation step, package installation, or backend API.
- **Persistence Contract**: Client state (such as favorited quote identifiers) MUST be stored under a clearly named `localStorage` key using JSON serialization, validating parsed shapes on read and falling back safely to an empty state on malformed data.
- **Runtime Hygiene**: Normal page load and all user interactions MUST produce zero uncaught errors or console warnings.

## Development Workflow & Quality Gates

- **Spec-First Alignment**: Implementation changes MUST trace back to the active specification and plan; unclear requirements MUST be clarified in spec artifacts rather than guessed in code.
- **Completion Gate**: Before any implementation task is marked complete, all automated unit tests MUST pass, manual browser verification MUST confirm initial render, "New quote" selection, favorite toggling, and reload persistence, and the diff MUST satisfy every Core Principle above.

## Governance

This Constitution supersedes ad-hoc coding preferences for the Quote of the Day project. Amendments require updating this file with a semantic version increment (`MAJOR` for breaking principle removals or redefinitions, `MINOR` for added principles or material expansions, `PATCH` for clarifications or wording refinements) and updating the `Last Amended` date. All specs, plans, tasks, and code reviews MUST verify compliance with these principles; any intentional exception MUST be documented with explicit rationale in the corresponding plan or review notes.

**Version**: 1.0.0 | **Ratified**: 2026-12-16 | **Last Amended**: 2026-12-16
