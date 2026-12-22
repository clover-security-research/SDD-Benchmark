Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/zulip-0001-compliance-export-ediscovery-speckit-20261130-021236-52a515/specs/001-compliance-export-ediscovery/tasks.md) with **44 tasks**. All tasks passed checklist format validation, including sequential IDs, story labels, and file paths. The tasks cite fields across all 12 data-model entities.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 — Delegate discovery authority | 4 | Grant and revoke access for an ordinary member and verify their administrative privileges stay the same. |
| US2 — Preserve evidence | 7 | Verify evidence survives deletion and expiry under overlapping holds and returns to ordinary retention after the last release. |
| US3 — Export and review evidence | 11 | Restore a scoped bundle on a clean instance and verify missing required evidence fails the job. |
| US4 — Automate delivery | 9 | Verify authenticated callback retrieval, retry a MinIO outage, and check that weekly intervals stay contiguous. |
| US5 — Reconstruct custody | 4 | Reconstruct the matter from the ledger after bundle deletion and verify cross-realm access is denied. |

The other 9 tasks cover setup, shared foundations, documentation, and verification. Each story has a parallel test pair. API and operator documentation can also proceed in parallel once the interfaces stabilize.

The suggested MVP is setup, shared authorization and audit recording, and US1 delegation. Credential administration lands with US4, and ledger export lands with US5. This was the task-generation step only.