# Specification Quality Checklist: Embedded Conversations

**Purpose**: Validate specification completeness and quality before proceeding to planning
**Created**: 2026-12-23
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

- Validated in one pass; no items failed.
- The PRD's system-design section (component names, endpoints, storage, token algorithm) was deliberately left out of the spec and is input for `/speckit-plan`. The reader token claims and embed script options are referenced as external contracts with host sites, not restated.
- Nobody was available for clarification. Thirteen PRD details were tightened or changed where they conflicted with the PRD's own goals (notably G4 and G5) or would let a host team extend its own reach; each is listed under "Decisions where this specification tightens or departs from the PRD" in the spec's Assumptions and should be reviewed by product and the embedding maintainer before planning. The ones with the largest planning impact:
  - Linking to an existing account needs the owner's one-time confirmation (PRD: immediate link by email).
  - Host team moderation is scoped to the host's articles (PRD: whole-category moderation via the existing category moderator mechanism, "no new moderation code").
  - The commenter list carries no email/IP columns (PRD: admin user-export columns).
  - Intranet marking is admin-only and limited to the host's own site (PRD: team-set, address checks off).
  - Reader-specific views are never shared-cached (PRD: one-minute shared cache on the per-reader page).
- The four PRD open questions are resolved in Assumptions (Q1 as the PRD leans, plus an explicit revoke action; Q2 "the moderators"; Q3 no backfill; Q4 out of scope here).
