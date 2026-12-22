Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/gitea-0011-apps-speckit-20261208-132535-e476d9/specs/001-add-gitea-apps/tasks.md) with **49 dependency-ordered tasks**. All tasks passed checklist validation for sequential IDs, story labels, and file paths. No extension hooks were configured.

| User story | Tasks | Independent verification |
|---|---:|---|
| US1 — Register and install a scoped bot | 12 | Publish a release as the bot on a selected repository and verify that uncovered or over-grant operations are denied. |
| US2 — Control or stop an installed app | 6 | Suspend one installation and verify that its existing token and ordinary deliveries stop while another installation stays active. |
| US3 — Act on behalf of a signed-in user | 6 | Verify user and app attribution on a permitted release, deny a write on a read-only repository, and verify consent revocation. |
| US4 — Receive events and report checks | 7 | Verify covered event delivery, eligible redelivery, and a required check bound to the originating app. |
| US5 — Register from a manifest | 4 | Redeem a reviewed manifest once, reject expired or repeated redemption, and verify the stored logo loads with its source offline. |

The remaining 14 tasks cover setup, foundations, and release verification. Parallel work includes registration and key handling, Git/LFS and package authorization, and lifecycle and grant review.

The checklist treats US1 as the MVP implementation slice and includes US2 in the first deployable increment so owners can immediately revoke access. Only the tasks step was run.