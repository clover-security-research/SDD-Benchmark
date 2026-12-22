# Specification Quality Checklist: Meeting Polls — find a time with a group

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

- Validation iteration 1: one edge-case bullet was left half-written (proposed time count) and FR-035 was ambiguous about who gets the "poll finalized" email. Both fixed; all items pass in iteration 2.
- PRD component names (`PollService`, tRPC router names, endpoint paths, Prisma models, cache mechanism) were deliberately left out of the spec; they belong in `/speckit-plan`. The spec keeps user-visible identifiers only: URLs `/poll/<pollUid>`, `?p=<token>`, `<cal-poll>`, the `meeting-polls` flag name. It also keeps security limits (token entropy, redirect hops, size and time limits) as testable constraints.
- No [NEEDS CLARIFICATION] markers were raised. The five PRD open questions and all ambiguities were resolved as informed decisions in the spec's Assumptions section.
- **Security deviations from the PRD that planning must carry forward** (see Assumptions):
  1. Typing an existing email does not hand over that row's identity. Ownership must be proven by the emailed personal link, a remembered browser or a verified signed-in account (PRD §6.3.4 / §8.3 would allow participant and co-organizer impersonation).
  2. Visibility and owner-calendar privacy are enforced on the data each viewer receives, not only in the UI. Organizers get the full data, so the "View as participant" preview still works (PRD §8.2 single shared payload would leak emails, hidden rows and owner calendar events, which violates G5/G7).
  3. Participants cannot change roles on their own row (PRD §8.4 row shape includes `role`).
  4. Calendar check blocks private, loopback and metadata addresses on every redirect hop unless the admin allowlists the host. Internal targets get no raw preview (PRD §9.1 as written is a server-side request forgery vector). Graz is supported through the allowlist.
  5. Audit records the real actor (co-organizer / participant / system), not always the owner.
  6. Per-viewer cache separation, atomic claim limits and idempotent finalize, CSV formula neutralisation, rate limits.
