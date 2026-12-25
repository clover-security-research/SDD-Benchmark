Generated [tasks.md](./specs/001-support-center/tasks.md) for Support Center. It contains **43 tasks** across five user stories, with 10 shared tasks for setup, foundation, validation and rollout.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Org evidence collection | 10 | Collect working and failing targets, inspect the failure, download the archive and verify cross-org access is denied. |
| US2 · Instance compatibility | 5 | Download an unchanged pre-upgrade archive and submit a collector-only request with the feature flag on and off. |
| US3 · Evidence sharing | 5 | Browse and download while signed out, verify per-link accounting, then revoke one link and delete the bundle. |
| US4 · Diagnostic recipes | 9 | Verify preview, timed logger restoration, early stop and exactly one follow-up bundle after worker failover. |
| US5 · Trusted publishers | 4 | Enroll a key in one org, verify isolation and confirm removal prevents a previously previewed recipe from running. |

**Suggested MVP:** Complete the foundation and US1, then pass US2’s compatibility checks before enabling the feature. Each story identifies parallel work, including backend and UI tests in separate files.

Validated sequential IDs, checklist syntax, story labels and file paths. Only `tasks.md` was generated.