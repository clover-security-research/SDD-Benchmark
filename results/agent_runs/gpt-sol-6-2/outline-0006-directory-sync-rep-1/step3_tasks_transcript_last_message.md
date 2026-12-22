Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/outline-0006-directory-sync-speckit-20261209-064555-c3f9b6/specs/001-directory-sync/tasks.md) for Directory Sync (SCIM 2.0). All 42 tasks passed checklist validation for sequential IDs, story labels, and file paths. The checklist identifies 17 tasks that can run in parallel once their prerequisites are met.

| User story | Tasks | Independent acceptance |
|---|---:|---|
| US1 · Cross-workspace offboarding | 9 | Close browser, collaboration, API-key, and OAuth access within 60 seconds in approved workspaces while preserving content and unrelated access. |
| US2 · Setup and delegation | 4 | Connect a provider, verify one-time token display and one-hour rotation overlap, then confirm delegation revocation takes effect immediately. |
| US3 · Provisioning and onboarding | 8 | Provision a joiner in an SSO-only workspace, match an existing account, and verify an email change invalidates the old link and the replacement works once. |
| US4 · Groups and roles | 5 | Verify role precedence and one-minute mapping convergence, then confirm an invalid membership batch rolls back in full. |
| US5 · Diagnostics | 5 | Verify filtered screen and export results match, with credentials redacted and expired or foreign entries excluded. |

The remaining 11 tasks cover setup, shared prerequisites, and release verification. The suggested MVP is the shared foundation plus US1, with seeded accounts and memberships for the offboarding demonstration.