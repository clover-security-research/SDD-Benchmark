Generated [tasks.md](./specs/001-directory-sync/tasks.md) for Directory Sync. It contains **43 dependency-ordered tasks**. All 43 passed validation for checklist format, sequential IDs, story labels and file paths.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Offboard a colleague | 7 | Deactivate across approved workspaces, verify interactive access ends within 60 seconds, and check credential handover through day 14. |
| US2 · Welcome a joiner | 6 | Provision and link accounts in an SSO-only workspace, then verify welcome links across devices and after an email change. |
| US3 · Delegate setup | 5 | Connect and rotate as a delegate, observe a real request within one second, then verify revocation and disablement. |
| US4 · Keep roles and groups current | 7 | Change overlapping memberships and mappings, then verify role precedence, collection access and one-minute convergence. |
| US5 · Diagnose provisioning failures | 6 | Filter a failed request and compare its redacted detail with the JSON export. |

The remaining **12 tasks** cover setup, shared foundations and release validation. Each story includes a pair of tasks that can run in parallel.

**Suggested MVP:** Complete phases 1–3 and validate offboarding with seeded connections and peer approvals. This makes session termination and credential handover testable before the delegated setup UI lands.