Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/grafana-0005-access-requests-speckit-20261208-132535-2ac367/specs/001-access-requests/tasks.md) with **45 tasks**. Verified sequential IDs, story labels, file paths, and explicit citations for every data-model field.

| Story | Tasks | Independent test |
|---|---:|---|
| US1 — Request resource access | 7 | Submit from a restricted link, approve in Grafana, and verify effective access, notifications, and redirect. |
| US2 — Decide through existing channels | 5 | Obtain two distinct eligible approvals and verify denial, replay, and Slack attribution. |
| US3 — Elevate during an incident | 7 | Grant Editor to a verified on-call Viewer and confirm the prior role returns on expiry. |
| US4 — Join a team | 5 | Approve permanent membership and verify that a timed-only policy limits the available durations. |
| US5 — Extend, expire, or revoke | 5 | Approve an extension, then revoke the grant and confirm independent access survives. |
| US6 — Configure policy | 5 | Compare default and inherited policies, verify redacted diagnostics, and confirm cleanup continues after admission is disabled. |

The suggested MVP is setup, shared foundations, and US1 using a seeded policy. The plan identifies parallel work in setup, foundations, and the backend and frontend tests for each story. New implementation filenames are proposed paths.