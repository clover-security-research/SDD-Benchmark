# Specification Quality Checklist: API Tokens & Connected Apps

**Purpose**: Validate specification completeness and quality before proceeding to planning
**Created**: 2026-12-12
**Feature**: [spec.md](../spec.md)

## Content Quality

- [x] No implementation details (languages, frameworks, APIs)
- [x] Focused on user value and business needs
- [x] Written for non-technical stakeholders
- [x] All mandatory sections completed

## Requirement Completeness

- [x] No [NEEDS CLARIFICATION] markers remain
- [x] Requirements are testable and unambiguous
- [x] Success criteria are measurable
- [x] Success criteria are technology-agnostic (no implementation details)
- [x] All acceptance scenarios are defined
- [x] Edge cases are identified
- [x] Scope is clearly bounded
- [x] Dependencies and assumptions identified

## Feature Readiness

- [x] All functional requirements have clear acceptance criteria
- [x] User scenarios cover primary flows
- [x] Feature meets measurable outcomes defined in Success Criteria
- [x] No implementation details leak into specification

## Notes

- Validation pass 1: all items pass.
- The spec keeps a few externally visible contracts from the PRD (secret format `zt_` + 40 base62, `401`/`INVALID_API_KEY` compatibility, HMAC-SHA256 hook signature, `zuliprc` download, scope names). These are user-facing and integration-facing behaviours that third-party apps depend on, not internal implementation choices, so they are kept intentionally. Internal design from the PRD (models, files, caching, queue worker) is left to `/speckit-plan`.
- No [NEEDS CLARIFICATION] markers were used; the PRD's four open questions and several security conflicts in the PRD were resolved as documented decisions in the spec's Assumptions section. These should be confirmed with stakeholders in `/speckit-clarify` or design review:
  - Approver-backed connections: requester can view/disconnect only (PRD §5.3.7 allowed rotate/edit).
  - Rotation hooks keep SSRF protections by default, same-host redirects only, and test delivery hides the response body (PRD §7.4/§4.5 differ).
  - Receipt email excludes the secret (PRD §11 included it).
  - Channel limits are enforced by the server on all endpoints, including live events and initial state (PRD §7.3 relied on client libraries).
  - Lifecycle security events also go to the organization audit log and history is kept 90 days after revocation (PRD §12 differs).
- Items marked incomplete require spec updates before `/speckit-clarify` or `/speckit-plan`
