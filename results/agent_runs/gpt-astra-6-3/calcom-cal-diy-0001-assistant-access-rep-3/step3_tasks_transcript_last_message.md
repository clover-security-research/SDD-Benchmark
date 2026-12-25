Generated [tasks.md](specs/001-assistant-access/tasks.md) for **Assistant Access**.

### Task breakdown

| Phase | Tasks | Independent acceptance check |
|---|---:|---|
| Setup and foundation | 14 | Disabled rollout and shared infrastructure |
| US6 — Control rollout | 4 | Admin permissions and capacity limits |
| US1 — Invite and join | 9 | Email and code activation, expiry and concurrent claims |
| US2 — Shared queue | 9 | 14 principals, privacy and competing decisions |
| US3 — Review and end access | 6 | Immediate revocation and retained history |
| US4 — Principal calendar | 6 | Permission levels and account isolation |
| US5 — Chat and digest | 10 | Seven providers, retries and unsigned decisions |
| Polish | 4 | Integration and release measurements |
| **Total** | **62** | |

**Parallel opportunities:** 29 tasks marked `[P]`, with execution examples for every story.

**Recommended MVP:** Setup and foundation → US6 → US1. Complete US2 and US3 before enabling delegation for real users.

**Validation passed:** All 62 tasks have sequential IDs, checkboxes, appropriate story labels and file paths. Constrained model fields have explicit citations. No extension hooks were registered.

Only the task-generation step was performed. No application code was changed.