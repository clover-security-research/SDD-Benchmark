Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0003-service-accounts-speckit-20261209-003156-dc4076/specs/001-service-accounts/tasks.md) for Service Accounts. It contains 50 tasks, including 34 marked for parallel execution. All tasks passed checklist format validation for sequential IDs, story labels, and file paths. New filenames in the checklist are proposed implementation paths.

| Story | Tasks | Independent test |
|---|---:|---|
| US1 Create and delegate | 6 | Create an account, notify its manager, verify share visibility, and add and remove group-derived access. |
| US2 Credential lifecycle | 7 | Exercise scoped DAV and OCS access, renewal, rotation, expiry, revocation, and disablement. |
| US3 Device pairing | 5 | Redeem two slots, deny a third device, and verify code exhaustion and concurrency limits. |
| US4 In-place conversion | 5 | Preserve files, shares, memberships, and existing app passwords while blocking interactive sign-in. |
| US5 Scheduled delivery | 8 | Test an approved receiver, recover from an outage, and verify handoff, retry limits, and sanitized history. |
| US6 Scan to me | 8 | Verify a recipient, deliver a PDF, list five eligible scans, and deny unauthorized retrieval. |

The suggested MVP is the shared foundation plus US1. Parallel opportunities include separate test suites and UI and API work once their prerequisites are ready. Only the task-generation step was performed.