Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/discourse-0004-moderation-appeals-speckit-20261208-235400-f150df/specs/001-moderation-appeals/tasks.md) for Moderation Appeals. It contains **47 tasks**, including 13 for setup, shared prerequisites, and cross-cutting validation.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 — Member filing | 11 | Follow a suspension notice, sign in, and file against the exact decision. Verify restricted navigation, filing deadlines, and concurrent submissions. |
| US2 — Notice appeals | 5 | Verify a matching notice email, file and reply, then verify again after the browser grant expires. |
| US4 — Independent review | 10 | Verify routing, exclude the original decision-maker, apply every supported outcome, and check retry behavior and party privacy. |
| US3 — Representatives | 3 | Redeem a forwarded invitation in another browser and verify that a public reference alone grants no access. |
| US5 — Reporting | 5 | Compare filtered public rows with the admin CSV and verify dashboard metrics and export permissions. |

The suggested MVP is **US1 for a member-filing demo**. The full P1 increment adds notice appeals and independent review before public rollout. The dependency graph identifies where test work can run in parallel and where shared route edits need to be sequenced.

Verified checklist formatting, sequential IDs, story labels, file paths, and resolving data-model citations. No extension hooks were configured. Only the tasks step was run.