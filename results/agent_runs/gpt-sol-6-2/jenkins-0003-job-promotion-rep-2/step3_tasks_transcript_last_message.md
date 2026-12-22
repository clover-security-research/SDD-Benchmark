Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0003-job-promotion-speckit-20261209-020314-64a724/specs/001-job-bundle-promotion/tasks.md) for Job Bundles & Controller-to-Controller Promotion. All 32 tasks passed checklist validation for sequential IDs, story labels, and file paths. Seven tasks cover shared setup, foundations, and final qualification.

| User story | Tasks | Independent test |
|---|---:|---|
| US1 · Import a bundle | 10 | Import a protected bundle between unlinked controllers, preserve build state, and verify full rollback on failure. |
| US2 · Pull from a linked controller | 5 | Promote as a destination-only user and verify that an identity change blocks browse and pull until trust is restored. |
| US3 · Approve a protected-folder promotion | 5 | Reject self-approval, require fresh review when content changes, preserve the deadline on refresh, and reject expired approval. |
| US4 · Start promotion from the source | 3 | Confirm the handoff under an authorized destination session and verify that rejected handoffs create no import or request. |
| US5 · Run a scripted import | 2 | Verify token-owner attribution for an ordinary import and an open approval request for a protected destination. |

**Suggested MVP** — Setup, foundations, and US1. The task list identifies parallel work for archive and secret handling, link persistence and verification, protection and request storage, and final telemetry and documentation.

I assigned proposed class and view paths within the plan’s modules and included automated test tasks for the specification’s mandatory acceptance scenarios. Only the Spec Kit task-generation step was performed.