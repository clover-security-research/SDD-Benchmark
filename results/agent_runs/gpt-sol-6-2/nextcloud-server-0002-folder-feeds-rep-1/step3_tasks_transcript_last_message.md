Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0002-folder-feeds-speckit-20261208-161908-e93424/specs/001-add-link-folder-feeds/tasks.md) with **48 dependency-ordered tasks**. All tasks were checked for sequential IDs, story labels where required, and repository-relative file paths.

| Story | Tasks | Independent verification |
| --- | ---: | --- |
| US1 · Import from a link | 6 | Verify a same-name import creates a separate copy, clears the pending row, and sends a notification. |
| US2 · Keep a shared file current | 9 | Refresh changed and identical content while preserving the original share link, favourite, and expected versions. |
| US3 · Maintain a colleague’s feed | 7 | Edit with saved credentials, revoke creator access, and verify pause, notification, and eligible takeover. |
| US5 · Control and review transfers | 6 | Exercise destination policy, concurrent transfer limits, and audit redaction. |
| US4 · Refresh from a build | 6 | Verify authorized triggers, signature rejection, rotation, and per-run overrides. |
| Setup, foundation, and final validation | 14 | Prepare fixtures, build shared services, and run automated and live acceptance checks. |

**Suggested MVP** is US1 after the shared foundation. The checklist identifies parallel test work for every story and places US5 before US4 to follow their P1 and P2 priorities.