Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0005-plugin-catalog-speckit-20261209-072515-fe7eb2/specs/001-plugin-catalog-requests/tasks.md) with **33 tasks** across eight phases. Verified that every task has a checkbox, sequential ID, applicable story label, and concrete file path. All 83 data-model field citations resolve.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Request and track installation | 5 | Two distinct approvals produce one queue action. The requester can trace the active version after restart. |
| US2 · Delegate catalog operations | 2 | First enablement pins installed plugins. Steward actions respect schedule, version policy, and advisory checks. |
| US3 · Install from a private site | 4 | A signed private site takes precedence, and another Steward cannot modify it. |
| US4 · Request a vendor plugin by URL | 3 | Valid URLs produce previews. Invalid URLs yield bounded, redacted diagnostics while prior approvals retain their revision history. |
| US5 · Recover and audit | 3 | Restore a verified backup or eligible source version, then trace the rollback with SystemRead. |

The other 16 tasks cover setup, shared infrastructure, and cross-cutting validation. The plan identifies parallel work on models and views, vendor preview and its UI, and rollback eligibility and controls.

**Suggested MVP** — Complete setup, foundation, and US1. Demonstrate a registered-site request through post-restart activation with zero administrator actions after setup. I kept validation in the story acceptance checks and packaged-controller quickstart.