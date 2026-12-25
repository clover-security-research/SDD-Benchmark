# Quickstart: validating Deployment Environments

## Prerequisites
- `make build` and a dev instance with `[actions] ENABLED=true`, `ENVIRONMENTS_ENABLED=true`, a registered runner (or fixtures-only for unit/integration tests).
- Users: admin, repo admin (Ravi), writers Dana and Sofia, a second reviewer, a read-only user.

## Automated checks
```bash
go test -run 'Environment|Deployment' ./models/actions/ ./services/actions/ ./modelmigration/...
make test-sqlite#TestIntegrationActionsEnvironment   # tests/integration/actions_environment_*_test.go
pnpm exec vitest repo-environments                    # only if TS was added
GITEA_TEST_E2E_FLAGS='tests/e2e/environments.test.ts' make test-e2e
make fmt lint-go lint-templates generate-swagger
```

## Manual scenarios (map to spec stories)
1. **US1**: create `staging`/`production` with different secrets; run a workflow echoing masked values per job; staging never sees production secrets; environment secret overrides a same-named repo secret.
2. **US2**: `production` with reviewers Sofia + second, min approvals 2. Dana triggers; run shows `awaiting_approval`; one approval keeps it paused, second releases; reject ends it; Dana (if also reviewer) and a read-only user cannot approve.
3. **US3**: restrict `production` to `main` and `v*`; push a branch workflow targeting it → job refused with audit entry; fork PR gets no environment secrets.
4. **US4**: 10-minute timer (use 1 minute in tests); re-run unchanged within window skips approval; re-run after pushing a new commit/workflow requires approval.
5. **US5**: filter the repo/site audit log by `actions:environment`; verify one entry per event and no secret values.
6. **US6**: write-only secret display; non-admin gets 403; rename keeps history name.
7. **US7–9 (1.29)**: simulate a gate with `curl` using the callback token (valid, forged, replayed, wrong run); break-glass as instance admin with/without reason; API calls per [contracts/rest-api.md](./contracts/rest-api.md); org environment inheritance.
8. **Flag off**: set `ENVIRONMENTS_ENABLED=false`; `environment:` is ignored, pages/API return 404, existing integration tests pass unchanged (SC-009).

Expected outcomes are the acceptance scenarios in [spec.md](./spec.md); entities in [data-model.md](./data-model.md).
