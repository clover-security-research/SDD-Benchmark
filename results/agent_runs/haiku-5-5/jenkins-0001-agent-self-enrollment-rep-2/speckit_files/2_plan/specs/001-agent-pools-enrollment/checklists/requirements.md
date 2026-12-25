# Specification Quality Checklist: Agent Pools & Self-Enrollment

**Purpose**: Validate specification completeness and quality before proceeding to planning
**Created**: 2026-12-24
**Feature**: [spec.md](../spec.md)

## Content Quality

- [x] No implementation details (languages, frameworks, APIs) — Internal classes, storage layout and Jenkins extension points from PRD §7 are left out. The enrollment HTTP contract (path, bearer header, JSON fields) is kept on purpose because machines and the Swarm migration depend on it (see Assumptions).
- [x] Focused on user value and business needs — Each user story names a persona and a PRD goal (G1–G5).
- [x] Written for non-technical stakeholders — Plain language; technical terms are limited to those the Jenkins audience already uses (agent, label, executor, node).
- [x] All mandatory sections completed — User Scenarios & Testing, Requirements, Success Criteria and Assumptions are filled in.

## Requirement Completeness

- [x] No [NEEDS CLARIFICATION] markers remain — Zero markers; each open point is resolved and listed under Assumptions.
- [x] Requirements are testable and unambiguous — Each FR has a single checkable behaviour with explicit codes and limits (e.g., FR-017 check order, FR-026 status codes, FR-032 10-second timeout).
- [x] Success criteria are measurable — SC-001 to SC-010 carry percentages, counts or times.
- [x] Success criteria are technology-agnostic (no implementation details) — Criteria are phrased as machine, pool and user outcomes.
- [x] All acceptance scenarios are defined — Nine user stories, each with Given/When/Then scenarios and an independent test.
- [x] Edge cases are identified — Edge Cases section covers name collisions, concurrency, revocation timing, prefix ambiguity, rotation, reserved labels, deletion mid-enrollment and hook failure modes.
- [x] Scope is clearly bounded — Non-goals from PRD §2 and §13 are carried into Assumptions; PRD open questions are decided.
- [x] Dependencies and assumptions identified — Assumptions cover the remoting dependency, the existing WebSocket transport, the feature switch and the PRD conflicts resolved.

## Feature Readiness

- [x] All functional requirements have clear acceptance criteria — Each FR maps to a user story scenario or an edge case; FR-001 to FR-045 are listed.
- [x] User scenarios cover primary flows — Join on boot, token lifecycle, team ownership, returning machines, admission hook, scale-out, read-only discovery, clean-up and pool moves.
- [x] Feature meets measurable outcomes defined in Success Criteria — Each SC is tied to a story or FR (SC-001/003/004 to US1/US6, SC-005 to US2, SC-006 to US4, SC-007/008 to US3 and FR-040–042).
- [x] No implementation details leak into specification — Same note as Content Quality above.

## Resolved Conflicts Found During Validation

- Bootstrap snippets carry a live bearer token, but PRD §8 makes the Bootstrap tab visible to all readers. Resolved: FR-041 masks the token for non-maintainers.
- PRD §8 makes the Activity tab visible to all readers, but it records source addresses and hook response bodies. Resolved: FR-041 limits those fields to maintainers and administrators.
- PRD FR-14 would let an enrollment take over any existing node with the same name, including manually created ones such as `mac-sign-01`. Resolved: FR-020 refuses with 409.
- PRD NFR-1 "no pool-wide lock" conflicts with ceiling and token limits. Resolved: FR-028 re-checks atomically at commit and never holds a lock during the hook call.
- PRD FR-16 lets a machine add any label, which would let a token holder claim scarce labels. Resolved: FR-029 adds reserved labels, empty by default.

## Notes

- All items pass after one iteration; no remaining clarification markers.
- Items marked incomplete require spec updates before `/speckit-clarify` or `/speckit-plan`.
