Generated [tasks.md](specs/001-image-verification-policy/tasks.md) with **44 tasks**, including 25 marked parallelizable.

| Phase | Tasks | Independent validation |
|---|---:|---|
| Setup and foundation | 14 | API registration, validation and gating |
| US1 — Signed images and provenance | 10 | Signature enforcement, coverage and cache reuse |
| US2 — Safe rollout | 5 | Actions, outages and audit records |
| US3 — Delegated trust | 6 | Tenant isolation and key rotation |
| US4 — Workflow identity | 6 | Private roots, identity and credential isolation |
| Polish | 3 | Race tests and integration acceptance |

**Suggested MVP:** US1 through T024, using inline signing keys and provenance enforcement.

All 44 tasks passed checklist-format validation. Dependencies, parallel execution examples and independent acceptance criteria are included. No other Spec Kit steps were run.