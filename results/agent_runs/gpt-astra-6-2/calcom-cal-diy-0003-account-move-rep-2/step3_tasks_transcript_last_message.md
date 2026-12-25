Generated [tasks.md](./specs/001-account-move/tasks.md) for **Account Move**. It contains **47 tasks**, including 22 marked for parallel work. All 47 passed checklist validation for sequential IDs, file paths and story labels where required.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Export | 7 | Export one of two mutual attendees. Verify host-only data, repeat downloads and revocation. |
| US2 · Settings import | 15 | Import a prepared bundle, follow original attendee links and retry without duplicates or notifications. |
| US3 · Sign-up import | 5 | Verify trusted signup, local verification fallback, existing-address handling and closed registration. |
| US4 · Admin batch | 5 | Confirm 31 inputs once and verify each account’s role, lock state and conflict outcome. |
| US5 · Cal.com import | 4 | Preview a paginated source, inspect reconnect actions and recover from a failed read with a fresh key. |

The remaining **11 tasks** cover setup, shared prerequisites and release validation. The suggested MVP is **owner export through T015**. After the shared import worker interface is ready, the seven domain writers can be implemented in parallel while preserving their required runtime order.

Only the task-generation step was performed.