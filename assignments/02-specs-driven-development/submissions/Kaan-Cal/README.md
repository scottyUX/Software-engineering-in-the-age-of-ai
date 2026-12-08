# Week 2 — Spec-Driven Development with Spec Kit

**Student:** Kaan Caliskan

**Student ID:** 220901543

## Project Repository

https://github.com/Kaan-Cal/spec-kit-week2

Original implementation commit: `febff34bb3198864e445f16c6ec2768bbadf5826`

## Deliverables

- Spec Kit constitution
- Feature specification
- Implementation plan
- Task breakdown
- Requirements checklist
- Research, data model and UI contract
- Working quote-of-the-day application
- Playwright browser tests
- Assignment writeup

## Implemented Features

- Random quote from a built-in collection
- New quote button
- Favorite toggle
- Persistent favorites using localStorage
- Storage error handling

## Specification Refinement

The original specification was refined before implementation
to explicitly define favorite addition, removal and persistence
across page reloads.

## Verification

Fresh verification on December 8, 2026:

- Playwright browser tests: 8/8 passed
- Implementation tasks: 12/12 completed
- Recorded convergence outcome: Converged
- Original repository working tree: clean

## Documentation

See [writeup.md](writeup.md) for the original prompts,
specification refinement, convergence outcome and reflection.

## Dependency Audit

Verification identified two vulnerabilities in development
dependencies: follow-redirects (high) and qs (moderate).

The production dependency audit reported zero vulnerabilities.
The original dependency versions were preserved for
reproducibility.
