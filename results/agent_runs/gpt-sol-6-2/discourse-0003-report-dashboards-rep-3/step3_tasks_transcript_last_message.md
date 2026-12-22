Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/discourse-0003-report-dashboards-speckit-20261208-234836-c45737/specs/001-report-dashboards/tasks.md) for Report Dashboards. It contains 41 tasks, including 8 for setup, foundations, and cross-cutting validation.

| Story | Tasks | Independent verification |
|---|---:|---|
| US1 · Build and view a team dashboard | 10 | Configure and reorder tiles, verify access by role, and confirm dashboard opens run zero reports. |
| US2 · Receive scheduled results | 8 | Verify weekday PM and monthly email delivery, recipient-specific controls, and suppression after access loss. |
| US3 · Share one tile with an outside viewer | 4 | Open a tile and its CSV signed out, verify the link survives layout edits, then revoke it. |
| US4 · Show a tile on an intranet | 5 | Compare approved and unapproved iframe hosts in light and dark modes, then remove host approval. |
| US5 · Move a dashboard between sites | 6 | Import with matching reports and verify that invalid files, parameters, or report references preserve the destination dashboard. |

**Suggested MVP** is setup, foundations, and US1. The checklist identifies parallel work within each story and calls out shared route, template, and locale files that need coordinated edits.

Verified that all 41 entries use unchecked boxes, sequential IDs, applicable story labels, and concrete file paths. Migration filenames are proposed and should be checked for timestamp collisions during implementation.