Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/gitea-0004-apps-speckit-20261222-020314-b918a3/specs/001-gitea-apps/tasks.md).

It contains 79 sequentially numbered tasks. All task lines passed the checklist format and file-path checks.

| Story | Tasks | Independent test criterion |
|---|---:|---|
| US1 — Register an app identity | 12 | Register under a user and organization; verify bot identity, owner access, key limit, and one-time private key disclosure. |
| US2 — Create from a manifest | 11 | Preview without creating, confirm, exchange the code once, and verify invalid or expired exchanges return no credentials. |
| US3 — Install with reviewed access | 10 | Install with selected repositories; verify exclusions, all-repository behavior, visibility rules, and that pending requests grant no access. |
| US4 — Use short-lived app access | 12 | Issue a narrowed credential; verify allowed operations, scope enforcement, expiry, revocation, and suspension behavior. |
| US5 — Authorize an app for a user | 8 | Verify access is limited to the user/install overlap, activity attribution, and token lifetime limits. |
| US6 — Manage events and stop access | 10 | Inspect signed event deliveries and retry history; suspend one installation and verify its access and deliveries stop independently. |
| US7 — Use bots in repository protections | 9 | Verify bot allowlists, check-write permission, and required-check behavior. |

Parallel opportunities include registration unit and integration coverage, manifest unit and integration coverage, and separate app credential API and repository enforcement work after shared credential context is in place.

**Suggested MVP:** Complete setup and foundation, then US1. The task file records the dependencies and acceptance criteria for subsequent stories. No implementation or test suite was run; this turn generated the task artifact only.