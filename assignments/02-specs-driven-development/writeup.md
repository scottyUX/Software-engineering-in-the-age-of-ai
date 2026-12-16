# Week 2 – Spec-Driven Development with Spec Kit

## 1. Prompts Used

The following prompts were used during the Spec Kit workflow:

**Constitution**
> Create principles focused on code quality, testing, and maintainability.

**Specify**
> A quote-of-the-day page: one random quote from a built-in list, a "New quote" button, and favoriting that persists across reloads.

**Plan**
> Use plain HTML/CSS/JavaScript, no backend; persist favorites in localStorage.

**Tasks**
> Generate an ordered task list based on the approved specification and implementation plan. Include setup, testing, implementation, and verification tasks.

**Implement**
> Implement the Quote of the Day application according to the approved specification, plan, and task list. Use plain HTML, CSS, and JavaScript without a backend.

**Converge**
> Review the implementation against the specification, identify missing requirements, and verify the application through tests and browser checks.

## 2. Specification Refinement

**Before:**
The original specification stated that the favorite toggle should clearly indicate its active favorite state. However, it did not define the exact button text or accessible state.

**After:**
The specification was refined to define exact button labels and accessibility behavior:

- Unfavorited quotes display "Add to Favorites" with `aria-pressed="false"`.
- Favorited quotes display "Remove from Favorites" with `aria-pressed="true"`.
- The toggle must update whenever the displayed quote changes.

**Impact:**
The requirement became more precise and testable. The implementation was checked against the refined requirement and already supported the specified behavior.

## 3. Testing and Implementation

The application was implemented using vanilla HTML, CSS, and JavaScript.

The following features were implemented:
- Random quote selection.
- New Quote button.
- Adding and removing favorite quotes.
- Displaying the favorite list.
- Persisting favorites using localStorage.

A test suite was created for quote selection, favorite management, and localStorage operations. All 11 tests passed during local testing.

## 4. Convergence Outcome

The application passed all 11 automated tests and its main features were checked in the browser. The implementation was manually verified against the refined specification.

The formal Spec Kit `/speckit-converge` agent stage has not yet been completed.

## 5. What I Learned

Spec-driven development initially felt like extra work because writing the constitution, specification, plan, and tasks took time before implementation. However, the detailed requirements made the implementation process easier to organize and helped clarify expected behavior. The refinement process was especially useful because it turned a vague accessibility requirement into specific, testable conditions. I also learned that testing before implementation helps identify missing functionality earlier.
