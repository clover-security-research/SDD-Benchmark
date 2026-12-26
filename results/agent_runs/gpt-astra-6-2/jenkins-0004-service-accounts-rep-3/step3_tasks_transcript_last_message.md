Generated [tasks.md](specs/001-service-account-access/tasks.md) with **28 dependency-ordered tasks** for Service Accounts & Keyless Pipeline Access. The suggested MVP is **US1**, which delivers folder-scoped static access without a configured identity provider.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Folder delegation | 5 | Build and cancel within scope, deny sibling access, revoke one token independently, and verify disable/re-enable behavior. |
| US2 · Mirror release and PR isolation | 5 | Deploy from either approved mirror, restrict review builds to checks, and withdraw release access independently. |
| US3 · Retries and restart | 3 | Complete 256 exchanges in one minute with warm p95 below 150 ms, and verify the original 12-hour token works at hour seven after restart. |
| US4 · Exchange diagnosis | 3 | Distinguish a verification failure from a rule mismatch and replay a draft correction without issuing a token or saving the rule. |
| US5 · Legacy bot import | 3 | Confirm the new account appears in both inventories and the legacy user’s existing token still works. |

The other **9 tasks** cover setup, shared foundations, and final integration. Each story has a parallel execution example. US3 and US4 can proceed concurrently after US2, and US5 can begin after US1.

Verified all 28 checklist entries have sequential IDs, phase-appropriate labels, and file paths. Only the task-generation step was performed.