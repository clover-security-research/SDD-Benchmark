Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0001-access-requests-speckit-20261208-161240-bcc06d/specs/001-file-access-requests/tasks.md) with **42 dependency-ordered tasks**, including 10 shared tasks. Verified that every task has a checkbox, sequential ID, appropriate story label, and file path. Checked 53 field citations against the data model.

| Story | Tasks | Independent test |
|---|---:|---|
| US1 · Request from a file link | 5 | Submit and replace a request. Verify only the latest remains pending. |
| US2 · Decide from Files, notifications, or email | 8 | Decide from each surface. Verify the resulting share or decline and confirm that opening an email link leaves the request pending. |
| US3 · Upgrade an existing share | 4 | Approve Edit and verify that the existing share keeps its ID and gains the approved permissions. |
| US4 · Request as an external visitor | 6 | Submit as email and federated visitors. Verify ordinary grants and throttling on attempt 21. |
| US6 · Follow or withdraw | 4 | Open status signed out, withdraw, and verify dismissal. Check expiry and its requester notice separately. |
| US5 · Automatically approve View | 5 | Verify an inherited rule grants View in the same visit and routes ineligible requests to manual review. |

The suggested MVP is **US1 plus setup and foundation**. Add US2 for an end-to-end request and decision workflow. The task list identifies parallel work for every story, including contract and browser tests and the Files and notification integrations once the decision routes are ready.