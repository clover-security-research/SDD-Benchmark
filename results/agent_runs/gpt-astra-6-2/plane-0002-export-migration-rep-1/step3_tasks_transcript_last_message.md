Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/plane-0002-export-migration-speckit-20261224-223315-fa58a3/specs/001-workspace-vault/tasks.md) for **Vault workspace export, backup and migration**. It contains 40 tasks across seven phases.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Export and download | 10 | Concurrent requests produce one complete archive. A member can resume the download, and an outsider cannot read job metadata. |
| US2 · Nightly backups | 7 | One backup runs per scheduled occurrence. Delivery failure leaves the local backup available, and expiry removes only Plane’s copy. |
| US3 · Clone a template | 8 | The clone has fresh IDs, intact references and a new administrator. Editing it leaves the source unchanged. |
| US4 · Migrate between instances | 6 | Upload and URL restores preserve IDs, grants and attachment bytes. Failed authorization prevents publication. |

The remaining nine tasks cover setup, shared infrastructure and release validation. **The suggested MVP is phases 1–3**, ending with encrypted export, member download and auditing.

Validated all 40 checklist entries for sequential IDs, file paths and applicable story labels. The checklist marks 18 tasks as parallelizable and gives a parallel execution example for each story.