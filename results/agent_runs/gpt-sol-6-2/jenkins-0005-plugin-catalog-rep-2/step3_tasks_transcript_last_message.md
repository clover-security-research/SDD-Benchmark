Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0005-plugin-catalog-speckit-20261209-072152-5bf21b/specs/001-plugin-catalog-requests/tasks.md) for **Plugin Catalog & Self-Service Plugin Requests**. It contains 43 tasks. All task IDs, checkboxes, story labels, file paths, and 74 data-model field citations passed validation.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Request and approve a plugin | 6 | Two Stewards approve a request and exactly one install completes in a scheduled window. |
| US2 · Run and maintain a curated catalog | 4 | First enablement pins installed plugins. Maintenance applies an eligible patch, skips warned artifacts, and waits for builds before restart. |
| US3 · Publish and use private plugins | 4 | Verify signed metadata, owner permissions, and site precedence for plugins and dependencies. |
| US4 · Request from a vendor URL | 4 | Preview metadata and archives, verify redacted diagnostics, and enforce trusted evidence before installation. |
| US5 · Recover and review history | 6 | Restore an eligible version, confirm safe restart, and verify audit access, approval export, and queue retention. |

The suggested MVP is **US1 plus setup and foundation**. The minimum scheduled execution path is in the foundation so US1 can reach Installed independently. The task list identifies parallel work for each story, including US3 site records and forms, US4 preview parsing and UI, and US5 rollback selection, CSV export, and audit views.