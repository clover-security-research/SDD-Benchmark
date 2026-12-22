Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/zulip-0010-api-tokens-speckit-20261209-044941-347c9e/specs/001-api-tokens-apps/tasks.md) with **45 dependency-ordered tasks**, including 10 shared setup, foundation, and release tasks.

| User story | Tasks | Independent verification |
|---|---:|---|
| US1 · Scoped tokens | 10 | Run a reporting client against two permitted channels. Verify live filtering, bot send attribution, and legacy authentication. |
| US2 · Connected apps | 8 | Complete direct and delegated consent, confirm only one claim returns a secret, and upgrade the existing credential. |
| US3 · Rotation | 8 | Test HTTPS delivery, verify both credentials during overlap, and trigger the final-failure notification. |
| US4 · Audit and revocation | 9 | Inspect credentials across users and verify that revocation and account changes stop subsequent requests and live events. |

The suggested MVP is setup, foundation, and US1. Each story identifies backend and frontend tests that can proceed in parallel. I verified sequential IDs, story labels, file paths, and citations for all fields in the data-model table.