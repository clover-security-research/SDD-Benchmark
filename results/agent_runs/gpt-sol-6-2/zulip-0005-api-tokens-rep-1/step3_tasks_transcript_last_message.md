Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/zulip-0010-api-tokens-speckit-20261209-043232-8c2e20/specs/001-api-tokens-apps/tasks.md) with 48 dependency-ordered tasks, including 20 marked for parallel execution.

| User story | Tasks | Independent verification |
|---|---:|---|
| US1 · Limited script or bot access | 12 | Issue a two-channel reporting token, verify restricted reads and live events, and confirm bot attribution in the allowed channel. |
| US2 · Connected app approval | 9 | Claim self-approved and delegated connections, then expand an existing grant while preserving its credential and identity. |
| US3 · Credential rotation | 8 | Verify signed delivery, the 24-hour credential overlap, and notification after the final failed retry. |
| US4 · Inventory and revocation | 8 | Inspect and revoke seeded credentials, then verify that both generations and existing event queues lose access. |

The suggested MVP is **US1**, with the shared foundation, personal and bot token issuance, one-time configuration export, and scoped API and live-event access.

Validated all 48 checklist entries for sequential IDs, story labels, and file paths, and checked 84 data-model field citations. No extension hooks were configured.