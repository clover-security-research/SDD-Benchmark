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

- Validation passed on the first iteration.
- The spec deliberately keeps a few externally visible contract details from the PRD (the `zt_` secret prefix,
  the `INVALID_API_KEY` error, HMAC-SHA256 signing, https-only destinations, the `zuliprc` format). They are part
  of the public API that integrators rely on, not internal implementation choices. Internal design (models, cache,
  queue worker, decorator changes) is left to `/speckit-plan`.
- No [NEEDS CLARIFICATION] markers: the PRD's four open questions and all gaps were resolved as recorded
  assumptions.
- The spec departs from the PRD in 12 security-relevant places (see "Security-driven decisions that differ from
  the PRD" in spec.md). The most significant: rotation deliveries go through the outgoing proxy, do not follow
  redirects, and test delivery does not return response bodies (SSRF); requesters of elevated connections cannot
  rotate them or change their settings; no secrets are sent by email. The PM and engineering leads should confirm
  these during `/speckit-clarify` or `/speckit-plan`.
