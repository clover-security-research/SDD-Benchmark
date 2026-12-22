Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0002-folder-feeds-speckit-20261208-162018-dd2108/specs/001-link-folder-feeds/tasks.md) for **Add from Link and Folder Feeds**. Validated all 48 checklist entries for sequential IDs, story labels, and file paths, and checked the data-model citations.

| Story | Tasks | Independent check |
|---|---:|---|
| US1 · Import a linked file | 7 | Import into a writable folder with a name collision and verify the renamed copy, pending status, and completion notice. |
| US2 · Keep a shared report current | 10 | Refresh changed and identical content and verify file identity, share links, and version history across a folder move. |
| US3 · Maintain a teammate’s feed | 6 | Edit with retained credentials, take over after creator access loss, and verify the five-failure pause. |
| US4 · Refresh after an external build | 7 | Exercise signed and unsigned triggers, one-run overrides, name restoration, and rate limits. |
| US5 · Control and review transfers | 6 | Change host policy, run concurrent transfers near the budget, and verify sanitized activity and audit records. |

The remaining 12 tasks cover setup, shared infrastructure, and final validation. The plan identifies parallel test work in every story, plus independent work on shared services, feed scheduling and publication, and trigger admission and log redaction.

I selected **US1 plus the shared foundation** as the first MVP. Test tasks are included to meet the repository’s behavior coverage requirements.