Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/grafana-0002-nightmare-plugin-hub-speckit-20261130-005917-f00845/specs/001-private-plugin-hub/tasks.md) for Private Plugin Catalog & In-App Provisioning. All 45 tasks passed checklist-format validation for checkboxes, sequential IDs, story labels, and file paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Submit and approve | 8 | Submit a signed release, review its verified contents, approve it, and confirm unauthorized approval is denied. |
| US2 · Install across stacks | 9 | Verify opted-in provisioning, manual public and private installs, and rejection of unverified candidates. |
| US3 · Preconfigure a data source | 6 | Install a working data source, verify credentials stay write-only, and retry without creating duplicates. |
| US4 · Control updates | 6 | Verify unpinned same-major updates, pin enforcement during concurrent approval, and explicit major upgrades. |
| US5 · Manage trust and isolated deployments | 6 | Rotate and withdraw keys, then install a signed first-party release from a registered source without public egress. |

The remaining 10 tasks cover setup, foundation, and cross-cutting validation. Each story identifies contract, service, and UI tests that can be written in parallel.

**Suggested MVP** is US1 after setup and foundation. US2 completes the P1 catalog-to-stack workflow.