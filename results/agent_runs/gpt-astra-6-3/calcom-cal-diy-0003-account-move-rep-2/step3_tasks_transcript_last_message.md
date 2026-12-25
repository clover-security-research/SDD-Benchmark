Generated [tasks.md](specs/001-account-move/tasks.md) for **Account Move**.

| Phase | Tasks | Independent validation |
|---|---:|---|
| Setup and foundation | 9 | Migration, configuration and worker readiness |
| US1 — Native account move | 17 | Move between instances and book with the source offline |
| US2 — Recovery and appointments | 5 | Retry interrupted imports without duplicates or broken links |
| US3 — Signup import | 6 | Verify registration and identity safeguards |
| US4 — Admin batch import | 6 | Onboard 31 users with correct permissions |
| US5 — Cal.com import | 5 | Verify conversion and temporary key disposal |
| Polish and rollout | 4 | Acceptance metrics and release gates |
| **Total** | **52** | |

**36 tasks** are marked parallelizable. All 52 passed checklist format validation, including sequential IDs, applicable story labels and file paths.

**Recommended MVP:** US1 after setup and foundational work, followed by US2 for complete P1 coverage.

Only the requested task-generation step was performed. No implementation changes were made.