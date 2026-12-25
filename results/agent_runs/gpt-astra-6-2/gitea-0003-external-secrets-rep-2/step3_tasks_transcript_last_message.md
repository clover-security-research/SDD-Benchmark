Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/gitea-0003-external-secrets-speckit-20261225-120537-c4bfcd/specs/001-actions-external-secrets/tasks.md) with **41 tasks**. All tasks passed format validation for checkboxes, sequential IDs, phase-appropriate story labels, and file paths.

| User story | Tasks | Independent acceptance check |
| --- | ---: | --- |
| US1 — Deploy with Vault | 10 | Two approved services receive only their requested fields. Logs mask both values, and fork-origin jobs make zero provider calls. |
| US2 — Manage connections and grants | 6 | An owner can replace credentials and inspect health. A maintainer is denied, and the backend independently enforces repository access. |
| US3 — Rotate and revoke credentials | 7 | The next resolution observes rotation or revocation. Concurrent jobs and retries have separate leases, and lost renewal stops the affected job. |
| US4 — Authorize and audit direct access | 5 | A tool can read only its granted field and loses access at job end. Authorized reviewers can trace the decision without seeing credentials. |

The remaining **13 tasks** cover setup, shared foundations, and release qualification. The suggested MVP is **US1 static Vault delivery**, using seeded owner configuration and approvals. After the foundation lands, US1 runtime work and US2 management work can proceed in parallel.

No task extension hooks were configured. Only the task-generation step was performed.