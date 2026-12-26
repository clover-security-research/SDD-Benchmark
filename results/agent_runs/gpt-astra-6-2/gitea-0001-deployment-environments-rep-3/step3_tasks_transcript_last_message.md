Generated [tasks.md](specs/001-deployment-environments/tasks.md) with **43 tasks**. The suggested MVP is US1 after the shared foundation, demonstrating that only the eligible executing job receives its target’s credentials. The full 1.28 pilot adds US2–US4. US5 covers 1.29.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Scoped credentials | 7 | Inspect runner payloads for staging, production, untargeted and ineligible jobs. |
| US2 · Deployment review | 7 | Verify distinct votes, eligibility loss, rejection and per-item batch outcomes. |
| US3 · Release window | 5 | Check branch versus tag handling, timer expiry across restart and approval reuse on retry. |
| US4 · Audit reconstruction | 4 | Reconstruct attempts after target deletion and detect altered or removed evidence. |
| US5 · Shared controls | 9 | Verify that a callback and an administrator override release only their respective attempts. |

The remaining **11 tasks** cover setup, foundations and final validation. Five foundation tasks can run in parallel, and each story has a pair of independent test tasks.

Verified all 43 checklist entries have sequential IDs, file paths and the required story labels. No extension hooks were configured. Only the task-generation step was performed.