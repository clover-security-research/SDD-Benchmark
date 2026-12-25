# Specification Quality Checklist: Assistant Access

**Purpose**: Validate specification completeness and quality before proceeding to planning
**Created**: 2026-12-24
**Feature**: [spec.md](../spec.md)

## Content Quality

- [x] No implementation details (languages, frameworks, APIs) — data model, endpoints and code structure are deliberately left to planning; remaining technical words are product terms (chat product names, the webhook address a user pastes)
- [x] Focused on user value and business needs
- [x] Written for non-technical stakeholders
- [x] All mandatory sections completed

## Requirement Completeness

- [x] No clarification markers remain — the four PRD open questions are resolved in Assumptions
- [x] Requirements are testable and unambiguous (each FR uses MUST with a single observable outcome)
- [x] Success criteria are measurable (time, percentage, count)
- [x] Success criteria are technology-agnostic
- [x] All acceptance scenarios are defined (8 user stories, Given/When/Then)
- [x] Edge cases are identified
- [x] Scope is clearly bounded (non-goals and v2 items listed in Assumptions)
- [x] Dependencies and assumptions identified

## Feature Readiness

- [x] All functional requirements have clear acceptance criteria (via the user stories and FR wording)
- [x] User scenarios cover primary flows (invite, join, inbox, chat, acting-as, manage, activity, calendar tab)
- [x] Feature meets measurable outcomes defined in Success Criteria
- [x] No implementation details leak into specification

## Review Findings Recorded in the Spec

These gaps were found in the PRD while writing the spec and resolved as requirements. Planning should verify them:

- **Calendar privacy (FR-035, SC-007)**: The PRD says assistants see busy time only, but the Calendar tab and availability troubleshooting view were not checked for event-title leakage. Verify before beta.
- **Calendar tab vs access level (FR-037, FR-038)**: The PRD opens the Troubleshooter from the Calendar tab, but the Troubleshooter sits in the Availability section, which is hidden at the Bookings level. Resolved by showing a busy/free view at every level and linking to Troubleshooter only at Bookings & availability or higher.
- **Join-code brute force (FR-006, FR-007)**: A 6-digit code is a bearer credential. Rate limiting and a block were added.
- **Chat delivery to internal addresses (FR-041, FR-042)**: Accepting internal hosts and following redirects widens the set of addresses the server will contact. Planning should decide how to limit this, for example by restricting who can set a channel to instance admins.
- **Accept/Decline links in shared channels (FR-046, FR-047)**: Anyone in a shared channel can act on these links. Scoped to one booking and expiring with the pending state.
- **Immediate revocation (FR-029)**: Access must be checked on the server for each action, not only from a session claim, or revocation will not be immediate.

## Notes

- Iteration 1: all items pass. No spec edits were needed after review.
- Items are checked against the spec as written. Re-run this checklist after `/speckit-clarify` changes the spec.
