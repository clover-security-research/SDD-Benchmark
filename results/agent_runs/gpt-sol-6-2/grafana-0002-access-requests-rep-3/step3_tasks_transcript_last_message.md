Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/grafana-0005-access-requests-speckit-20261208-132535-b4cf79/specs/001-access-requests/tasks.md) with **46 dependency-ordered tasks**, including 15 marked for parallel execution. All tasks passed checklist validation for sequential IDs, story labels where required, and concrete file paths.

| Story | Tasks | Independent test |
|---|---:|---|
| US1 · Resource access | 8 | Request View from a restricted dashboard, approve as a folder admin, and verify access and cross-org role None membership. |
| US2 · Approval channels | 6 | Record partial approval in Slack, settle through Grafana or an email link, and verify the same Slack card updates and self-approval is blocked. |
| US3 · Incident elevation | 6 | Verify on-call Editor access, expiry, and fallback to human review. |
| US4 · Team membership | 4 | Approve permanent membership and verify that temporary requests respect duration limits. |
| US5 · Grant lifecycle | 5 | Extend from a reminder, revoke the same grant, and verify independent access survives. |
| US6 · Policy administration | 4 | Verify folder inheritance, child overrides, and redacted schedule test output. |

The remaining 13 tasks cover setup, foundation, and cross-cutting validation. The suggested MVP is **US1**, using seeded policies and authenticated Grafana approval.