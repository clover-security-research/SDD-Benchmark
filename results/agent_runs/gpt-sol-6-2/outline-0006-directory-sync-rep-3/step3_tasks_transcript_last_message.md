Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/outline-0006-directory-sync-speckit-20261209-065135-364496/specs/001-scim-directory-sync/tasks.md) with 40 tasks. All tasks passed checklist validation for sequential IDs, story labels, and file paths.

| Story | Tasks | Independent acceptance check |
| --- | ---: | --- |
| US1 · Connect and delegate | 6 | A delegated operator connects an IdP, sees its test request within one second, and can rotate credentials without gaining general admin access. |
| US2 · Provision a joiner | 6 | New and returning users reach their workspace from welcome links in an SSO-only workspace. |
| US3 · Offboard and reactivate | 7 | Linked accounts lose access within 60 seconds, retain their content, and can be reactivated. The unrelated workspace is unaffected. |
| US4 · Enforce roles and groups | 7 | A 1,000-member update applies atomically, role precedence works, and local edits to managed fields are rejected. |
| US5 · Diagnose failures | 5 | Filtered logs and JSON exports match, with the same credential redaction, workspace scope, and retention cutoff. |

Each story has parallel test tasks. US5 can also proceed alongside US2–US4 once US1 delivers request capture and authorization. The suggested first demo is US1 after setup and foundational work. The full P1 increment includes US1–US4.

Only task generation was performed.