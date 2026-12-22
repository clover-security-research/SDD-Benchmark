Generated [Team Accounts tasks.md](/data/tmp/ec2-user/agent_worktrees/discourse-0006-team-accounts-speckit-20261209-050912-787779/specs/001-team-accounts/tasks.md) with 41 dependency-ordered tasks. All tasks passed checklist format validation for sequential IDs, story labels, and file paths. Ten tasks are marked parallelizable across five pairs of independent test-writing tasks.

| Story | Tasks | Independent test |
|---|---:|---|
| US1 — Convert an established account | 6 | Convert an existing moderator, verify identity and history are preserved and old access ends, then revert and recover through a verified reset. |
| US2 — Publish and maintain team posts | 6 | Reply to a visible closed topic as the team, edit a post moved out of scope, and verify a denied submission preserves the draft. |
| US3 — Approve new team content | 7 | Reject one writer submission and race two approvals on another. Verify exactly one publication with the original writer’s attribution. |
| US4 — Work the team inbox | 8 | Switch as a manager, reply to a PM, change a preference, receive a DiscourseHub push, and verify access ends when ownership is removed. |
| US5 — Staff a team and coordinate its work | 9 | Verify enrollment, shared read state, private attribution, and access removal, including for a 140-member team. |
| Setup, foundation, and final verification | 5 | |

**Suggested MVP** — Complete setup, foundation, and US1 to validate conversion, credential revocation, and recovery. US2 and US3 then deliver the initial delegated publishing workflow.

The checklist uses proposed filenames for new code and leaves migration timestamps for Rails to assign during implementation. Only `tasks.md` was created.