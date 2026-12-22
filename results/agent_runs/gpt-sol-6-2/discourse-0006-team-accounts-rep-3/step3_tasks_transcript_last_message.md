Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/discourse-0006-team-accounts-speckit-20261209-051628-7919bb/specs/001-team-accounts/tasks.md) for Team Accounts. All **39 tasks** passed checklist format validation for sequential IDs, story labels, and file paths.

| Story | Tasks | Independent verification |
|---|---:|---|
| US1 · Convert an existing account | 6 | Convert a moderator, verify identity preservation and credential revocation, then revert and reset the password. |
| US2 · Publish and edit as a team | 7 | Publish as a writer, edit after recategorization, and verify that a stale submission fails after membership loss. |
| US3 · Review submissions | 6 | Verify pending content stays private, concurrent approvals publish once, and rejection leaves content unpublished. |
| US4 · Switch into a team | 6 | Switch on web and DiscourseHub, use the team inbox and preferences, and verify revocation after ownership loss. |
| US5 · Staff the team and follow activity | 6 | Enroll through the existing group, verify roster visibility, and compare shared read state and private notifications across roles. |

The remaining 8 tasks cover setup, foundations, and cross-cutting work. Each story identifies parallel verification tasks. US3 and US4 can also proceed in parallel after US2 with coordination on shared files.

**Suggested MVP** is setup, foundations, and US1. The checklist includes automated coverage called for by the plan and quickstart.