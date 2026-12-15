# Week 2 — Spec-Driven Development with Spec Kit

## Prompts Used

### Constitution

/speckit-constitution Create principles focused on code quality, testing, and maintainability.

### Specify

/speckit-specify A quote-of-the-day page: one random quote from a built-in list, a "New quote" button, and favoriting that persists across reloads.

### Specification Refinement

Refine the specification so that favoriting is explicitly a toggle: when the currently displayed quote is not a favorite, the favorite control adds it to favorites; when it is already a favorite, using the control removes it. The favorite state must remain correct after a page reload. Update the specification and its quality checklist as needed. Do not implement the feature yet.

### Plan

/speckit-plan Use plain HTML/CSS/JavaScript, no backend; persist favorites in localStorage.

### Tasks

/speckit-tasks

### Implement

/speckit-implement

### Converge

/speckit-converge


## Spec Refinement — Before and After

### Before

The initial specification required a way to mark a quote as a favorite and persist favorites across page reloads. However, it did not explicitly define what should happen when the favorite control was used on a quote that had already been saved.

### After

I refined the specification before implementation so that the favorite control explicitly behaves as a toggle. If the current quote is not a favorite, using the control adds it to favorites. If it is already a favorite, using the same control removes it. The specification was also updated to require the correct favorite state to be restored after a page reload.

This refinement removed ambiguity from the expected behavior before implementation began.


## Convergence Outcome

The implementation reached **Converged** on the first convergence check.

Spec Kit reported that the implementation satisfied the specification, plan, existing tasks, and constitution, so no additional convergence tasks were required. All 12 implementation tasks were complete and all 8 Playwright browser tests passed.


## What I Learned

Spec-driven development initially felt like extra work because I had to define and review the constitution, specification, plan, and tasks before writing the actual application. However, refining the favorite behavior before implementation showed me why this process can be useful, because an ambiguity was resolved before it could become a coding problem. The specification and plan also gave the coding agent much clearer boundaries, so I could evaluate its implementation against explicit requirements instead of only checking whether the page appeared to work. I learned that SDD adds overhead for a small feature, but that overhead can pay off by making requirements, testing, and later changes more predictable.