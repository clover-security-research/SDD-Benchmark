# Specification Quality Checklist: Time Tracking — Worklogs, Timesheets & Billable Reports

**Purpose**: Validate specification completeness and quality before proceeding to planning
**Created**: 2026-12-26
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

- Validated in one pass on 2026-12-26; all items pass.
- The PRD's system-design sections (endpoints, data tables, task names, cache keys) were deliberately left out of the spec; they are input for `/speckit-plan`. "Public API", "CSV", "ICS" and "Xero-ready CSV" are kept because they are user-facing product capabilities, not implementation choices.
- No clarification questions were asked (nobody was available). Every decision is recorded in the spec's Assumptions section. Ten of them change behaviour the PRD describes, because the PRD as written contradicted its own goals on rate privacy, approval integrity and work-item visibility, or allowed calendar feeds to reach non-public addresses. These need PM and eng-lead review before or during `/speckit-plan`:
  - entry value and report Value limited to billing managers and workspace admins;
  - report results shared only between viewers with identical access;
  - "Calendar servers on your network" moved from workspace admins to the instance admin (Kestrel's private Nextcloud is not reachable from Cloud);
  - every redirect checked; no response excerpt for on-network servers;
  - no self-approval; approval tied to the content the approver saw; exact locking;
  - pasted work-item references resolve only to work items the person can open;
  - approvers see entry detail only for projects they can access.
- Accepted for v1 and worth revisiting after beta: a week's approver depends on where time was logged, so it can be influenced by the author or a project admin.
- The project constitution (`.specify/memory/constitution.md`) is still the unfilled template, so there were no principles to check the spec against.
