Generated [tasks.md](specs/001-team-accounts/tasks.md) for Team Accounts. It contains **39 tasks**: 32 across five user stories and seven for setup, shared foundations, and release verification.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Account continuity | 7 | Convert and revert a moderator account. Verify existing links survive, old sessions and credentials fail, and recovery reaches the new address. |
| US2 · Team publishing | 7 | Have two writers publish and edit as the team, including a restricted reply and a historical FAQ outside the configured categories. |
| US3 · Editorial review | 6 | Queue a topic and reply, reject one, and approve the other concurrently. Verify it publishes exactly once at approval time. |
| US4 · Manager shifts | 6 | Complete an inbox shift on web and Hub. Verify demotion ends switched access and team push delivery. |
| US5 · Team coordination | 6 | Enroll a writer by domain, share notification read state across members, and verify attribution follows roster visibility. |

**Suggested MVP:** setup, foundation, and US1, totaling 11 tasks. Each story has a pair of regression-coverage tasks that can run in parallel. After US2, editorial review and manager shifts can also overlap with coordinated edits to shared files.

Validated all 39 checklist entries for sequential IDs, file paths, and phase-appropriate story labels. No extension hooks were configured.