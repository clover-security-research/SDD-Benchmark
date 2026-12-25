# Quickstart: Validation

Prerequisites: dev build (`make help`), `[actions] ENABLED=true`, `ENVIRONMENTS_ENABLED=true`, a runner, audit logging enabled.

1. **Unit/model tests** (fast): `go test -run 'Environment|Deployment|Gate' ./models/actions/ ./models/secret/ ./services/actions/ ./services/audit/`
2. **Migration**: run the `v29` migration test (see `docs/testing.md#migration-tests`).
3. **Integration**: `make test-sqlite#TestActionsEnvironment` (tests/integration/actions_environment_test.go) covers: secret isolation (US1), approval/self-approval/non-write reviewer/bulk (US2), audit entries per FR-030 (US3), branch policy + timer (US4), re-run reuse and invalidation (US5), forged/replayed/expired gate callbacks and blocked gate URL (US6), org inheritance (US7), break-glass authz and reason (US8), API permission parity and no secret values (US9), fork PR and feature-off behaviour.
4. **Manual**: create `production` with one reviewer, a secret and branch rule `main`; push a workflow with `environment: production`; confirm the run is held, the reviewer sees the commit/changes and approves, the job sees the secret, and the audit log filtered by `environment` shows the full lifecycle.
5. **Lint**: `make fmt`, `make lint-go`, `make lint-templates`, `make lint-js`, `make generate-swagger`.

Expected: every unauthorised attempt refused; no secret values in UI, API or audit output.
