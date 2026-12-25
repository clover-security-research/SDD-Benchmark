Generated [tasks.md](./specs/001-plugin-catalog/tasks.md) with **37 tasks**. All 37 passed checklist validation for sequential IDs, phase-appropriate story labels, and file paths. Eight tasks cover story acceptance tests, including two separate suites for US1. No extension hooks were registered.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Two sign-offs | 9 | Concurrent second approvals produce one install. The running build finishes before restart. |
| US2 · Delegation | 3 | First enablement pins installed plugins. Removing an entry cancels its queued upgrade and preserves the installed version. |
| US3 · Internal repository | 5 | A verified private site supplies the next eligible patch, and the queue identifies its source. |
| US4 · Vendor request | 3 | A requester corrects a landing-page URL and reviewers see the archive details and edit history. |
| US5 · Change history | 4 | An auditor can reconstruct revisions, distinct approvals, and the installed artifact after queue expiry. |
| US6 · Rollback | 3 | Scheduled and immediate restores apply eligible versions and visibly skip warned targets. |

The remaining **10 tasks** cover setup, shared foundations, and final validation. The suggested MVP is **T001–T016**, from controller setup through a registered-site request, two approvals, installation, and verified restart. The checklist identifies parallel work for every story, including HTTP and resolver tests for US1 and repository fixtures and documentation for US3.