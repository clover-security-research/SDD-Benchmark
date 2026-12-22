Generated and validated [Account Move tasks.md](/data/tmp/ec2-user/agent_worktrees/calcom-cal-diy-0003-account-move-speckit-20261209-004601-889b45/specs/001-account-move/tasks.md). All 46 tasks have sequential IDs, file paths, and story labels where required.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 — Export my account | 5 | Verify ownership scope, completion email, repeated signed-out downloads, and link revocation. |
| US2 — Import into my existing account | 14 | Interrupt and retry an import, then apply a newer snapshot. Verify destination identity, attendee links, and zero duplicates or booking side effects. |
| US3 — Sign up from a bundle | 4 | Verify trusted proof, ordinary verification fallback, duplicate-email handling, and closed-signup denial. |
| US4 — Onboard a group | 4 | Run a 31-bundle batch and verify per-bundle outcomes, explicit privilege approvals, and admin-only access. |
| US5 — Import from Cal.com | 4 | Verify default and approved self-hosted sources, reconnect guidance, and retry without a stored API key. |

The other 15 tasks cover setup, shared prerequisites, and cross-cutting validation. Parallel work includes export projections and email, import staging and matching, and the Cal.com adapter and form.

The suggested MVP is setup, foundation, and US1 export. Adding US2 completes the self-service move workflow for beta.