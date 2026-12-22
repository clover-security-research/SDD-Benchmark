Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/grafana-0002-nightmare-plugin-hub-speckit-20261127-215542-14975c/specs/001-private-plugin-hub/tasks.md) for Private Plugin Hub. All 45 tasks passed checklist validation for sequential IDs, story labels, and file paths. All 71 data-model field citations resolved.

| Story | Tasks | Independent test |
|---|---:|---|
| US1 · Publish and approve | 9 | Submit two signed versions and verify pending restrictions, review diffs, and curator attribution. |
| US2 · Install across stacks | 11 | Install a selected version manually and through opt-in provisioning. Verify credential-safe previews, bounded rollout, and duplicate-free retries. |
| US4 · Manage trust and sources | 8 | Rotate and retire signing keys, verify isolated installation, and confirm unsigned legacy builds are rejected. |
| US3 · Control updates and pins | 5 | Verify pins hold, eligible same-major updates advance unpinned stacks, and failed updates preserve the working version. |

The remaining 12 tasks cover setup, foundation, and cross-cutting work. The checklist identifies parallel opportunities for contract tests, provisioning and runtime activation, and trust administration.

The suggested MVP is US1 with a preconfigured entitled account, registered source, and protected signer. The checklist keeps the three P1 stories in specification order and places P2 updates and pins after them.