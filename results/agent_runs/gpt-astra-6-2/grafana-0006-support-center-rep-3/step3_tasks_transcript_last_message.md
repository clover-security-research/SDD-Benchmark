Generated [tasks.md](specs/001-support-center/tasks.md) for the Support Center. All **37 tasks** passed checklist validation for sequential IDs, applicable story labels and file paths. Only the task-generation step was performed.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Org evidence collection (P1) | 10 | Create, inspect, download and delete a bundle. Verify cross-org denial and mandatory outputs. |
| US2 · Share evidence (P1) | 5 | Inspect and download anonymously, revoke one link independently, then verify deletion closes all access. |
| US4 · Instance diagnostics (P1) | 4 | Retrieve a pre-upgrade archive and replay an existing collectors-only request as server admin. |
| US3 · Timed diagnostics (P2) | 8 | Apply and stop a signed recipe, verify logging restoration, and confirm two replicas produce one scheduled bundle and share. |

The remaining **10 tasks** cover setup, shared foundations, verification and rollout. The suggested MVP is **US1 after the shared foundation**. US4 precedes US3 to keep P1 compatibility work ahead of P2 recipes. Each story identifies backend and frontend test tasks that can proceed in parallel.