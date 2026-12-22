Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0003-service-accounts-speckit-20261209-003430-8ed4bf/specs/001-service-accounts/tasks.md) with **48 tasks**. All tasks passed the checklist format validation for checkboxes, sequential IDs, story labels, and file paths.

| Scope | Tasks | Independent acceptance check |
| --- | ---: | --- |
| US1 · Create and delegate a service account | 13 | Share a folder, verify scoped DAV access and credential cutoffs, then confirm conversion preserves existing access. |
| US2 · Pair a device | 7 | Submit three concurrent requests to a two-place code and confirm exactly two distinct credentials are issued. |
| US3 · Rotate credentials without downtime | 9 | Recover an approved receiver within the retry window and verify the old credential stops working at acknowledgment or its original expiry, whichever comes first. |
| US4 · Send scans to a verified recipient | 9 | Upload six scans, verify the latest five eligible deliveries, and confirm unrelated files stay inaccessible. |
| Setup, foundation, and release validation | 10 | |

**Suggested MVP** is US1. US2 and US3 can build on US1 in parallel, and US4 depends on pairing from US2. The checklist identifies parallel work within each story and records proposed filenames and migration placement.

Only `tasks.md` was generated. Implementation and runtime validation are future checklist tasks.