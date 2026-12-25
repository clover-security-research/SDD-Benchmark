Generated [tasks.md](./specs/001-deployment-environments/tasks.md) for **Deployment environments and approval gates**. All **45 tasks** passed checklist validation for sequential IDs, story labels and file paths. **13 tasks** are marked for parallel execution.

| User story | Tasks | Independent acceptance check |
| --- | ---: | --- |
| US1 · Isolate credentials | 10 | Inspect runner claims for staging, production, untargeted and fork jobs. Each receives only its authorized values. |
| US2 · Review deployments | 10 | Vary the source ref, reviewer quorum and timer independently. Confirm batch decisions affect only selected attempts. |
| US3 · Reconstruct a release | 5 | Reconstruct a success and a rejection from audit evidence within five minutes, even after policy edits and environment deletion. |
| US4 · Govern shared deployments | 10 | Verify that external decisions and emergency waivers affect only their intended attempt and appear in the correct repository history. |

The remaining **10 tasks** cover setup, foundations and cross-cutting verification. The suggested **MVP is US1 after the foundation**. The 1.28 release checkpoint also requires US2 and US3. US4 is scheduled for 1.29.

Only the task-generation step was performed.