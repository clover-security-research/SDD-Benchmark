Generated [Workspace Vault tasks.md](/data/tmp/ec2-user/agent_worktrees/plane-0003-export-migration-speckit-20261127-113905-ea306d/specs/001-workspace-vault/tasks.md) with **44 dependency-ordered tasks**. Validated sequential IDs, checklist format, story labels, file paths, and data-model references.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Export and download | 9 | Race two export requests, verify the encrypted archive contains only live data, and resume an authorized download. |
| US2 · Scheduled backups | 9 | Trigger one scheduled backup, verify every delivery adapter, retry a failure, and confirm service-copy expiry. |
| US3 · Clone | 9 | Clone a fixture and verify fresh IDs, working attachments, operator admin access, and approved assignments. |
| US4 · Cross-instance migration | 8 | Restore an independently keyed archive, verify preserved IDs, and check that denied or invalid imports expose no partial changes. |

The other 9 tasks cover setup, foundations, and release validation. The checklist identifies parallel work in every story, including independent test files, snapshot and encryption work, and archive validation and transforms.

**Suggested MVP:** Setup, foundations, and US1. The checklist assigns dedicated API and web module paths where the plan leaves filenames open.