Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/grafana-0005-access-requests-speckit-20261208-132535-8cce5c/specs/001-access-requests/tasks.md) with 44 tasks. All tasks passed checklist validation for sequential IDs, story labels, and file paths. Only the task-generation step was performed.

| Story | Tasks | Independent test |
|---|---:|---|
| US1 Request resource access | 6 | Submit from a restricted cross-org dashboard link, approve as folder admin, and verify access and automatic navigation. |
| US2 Decide across channels | 6 | Approve through an authenticated email link and Slack as two distinct actors. Verify one grant and both timeline entries. |
| US3 Elevate during an incident | 5 | Verify an on-call responder gains usable access within one minute and an off-call requester follows human approval. |
| US5 Extend, expire, or revoke | 6 | Extend the existing grant, then verify expiry and revocation preserve independently assigned access. |
| US4 Join a team | 4 | Verify temporary and policy-permitted permanent membership, then revoke the permanent grant. |
| US6 Manage policies | 5 | Verify policy inheritance, overrides, and that only authorized admins can edit policies or test sources. |

The other 12 tasks cover setup, shared prerequisites, and final validation. Parallel work includes feature configuration, target and policy resolution, and separate test suites within each story.

**Suggested MVP** — Complete setup, shared prerequisites, and US1 to validate restricted-link submission, authenticated approval, and effective access.