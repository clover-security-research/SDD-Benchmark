Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/outline-0006-directory-sync-speckit-20261209-064711-77a01e/specs/001-scim-directory-sync/tasks.md) with **39 tasks**, including 10 shared tasks and 17 marked for parallel execution. I checked the checklist format, sequential IDs, story labels, and file paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Connect and delegate | 7 | Enable sync, delegate management, rotate credentials, and verify discovery logging and immediate token revocation on disablement. |
| US2 · Offboard users | 8 | Deactivate across two approved workspaces, verify access ends within 60 seconds, and confirm reactivation leaves old credentials revoked. |
| US3 · Provision before sign-in | 7 | Redeem a welcome link in an SSO-only workspace with the expected group access, then confirm SSO links to the same account. |
| US4 · Manage roles and groups | 4 | Verify role precedence, atomic membership updates, mapping recalculation, and local edit restrictions. |
| US5 · Diagnose failures | 3 | Compare filtered diagnostics with the JSON export and verify redaction, permissions, and retention. |

The suggested MVP is setup, foundation, and US1. US5 can begin after US1 alongside the lifecycle and provisioning work. The checklist uses seeded managed accounts for US2 and a seeded mapping for US3 so both can be verified before later settings work lands.