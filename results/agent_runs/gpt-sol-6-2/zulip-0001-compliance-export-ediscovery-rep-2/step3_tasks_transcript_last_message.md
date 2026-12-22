Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/zulip-0001-compliance-export-ediscovery-speckit-20261130-013305-801b3d/specs/001-compliance-export-ediscovery/tasks.md) with **43 dependency-ordered tasks**, including 15 marked for parallel execution and 8 covering shared setup, foundations, verification, and rollout.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 — Delegate access | 2 | Grant and revoke membership and verify authorization boundaries. |
| US2 — Preserve evidence | 7 | Verify overlapping holds preserve evidence through deletion, retention, archive purge, and account removal. |
| US3 — Collect and verify | 11 | Reconcile a multi-batch export after clean-instance import, then verify zero-result and incomplete-export behavior. |
| US4 — Automate delivery | 10 | Verify callback and S3 delivery, retry behavior, and schedule cursor advancement after confirmed success. |
| US5 — Reconstruct activity | 5 | Reconcile human and token actions after bundle deletion, and verify revocation and polling behavior. |

US1 is the first independently testable milestone. US1–US3 form the smallest end-to-end manual discovery MVP.

Verified every task’s checklist format, sequential ID, story label where applicable, and file path. Also verified citations for every field listed in the data-model table. No extension hooks were configured.