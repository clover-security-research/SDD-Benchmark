# Quickstart: validating Rulesets & Push Protection

Prerequisites: `make help` for targets; Go toolchain per `go.mod`; `make build` (tags `sqlite sqlite_unlock_notify`).

## Automated
- Unit: `go test -run 'Test' ./modules/secretscan/ ./models/ruleset/ ./services/ruleset/`
- Migration: `go test -run '^Test_.*Ruleset' ./modelmigration/v1_27/` (see `docs/testing.md#migration-tests`)
- Integration (sub-2s each): `make test-sqlite#TestRuleset` style filter for `tests/integration/ruleset_*_test.go`
- E2E: `GITEA_TEST_E2E_FLAGS='tests/e2e/ruleset.test.ts' make test-e2e`
- Gates: `make fmt`, `make lint-go`, `make lint-js`, `make lint-css`, `make lint-templates`, `make generate-swagger`

## Manual scenarios (map to spec stories)
1. **US1** Create org ruleset (`*` except `sandbox-*`, default branch, block force push + require PR); verify default Evaluate, switch to Active; direct/force push rejected naming ruleset; accepted in `sandbox-1`; repo admin sees read-only.
2. **US2** Push `AWS_SECRET_ACCESS_KEY=...` in `deploy/env.sh`: rejected with file/line/link; open link as pusher (full value) and as another user (masked/forbidden).
3. **US3** Submit bypass request via link; approve as reviewer team member; rebase and re-push within 24 h accepted; requester cannot approve own; expiry via adjusting clock in test.
4. **US4** Push commits signed with registered key and non-matching email: accepted; unsigned: rejected naming commit.
5. **US5** Actions workflow pushing with the automatic token passes when Actions on bypass list; Insights shows bypassed.
6. **US6** Add check against a local test HTTP service, Test connection, push, see `ruleset/<name>` status; verify signature header.
7. **US7** Insights filters (repo and org); anonymous view of a public repo; retention via `[ruleset] INSIGHTS_RETENTION`.

Config checks: `[ruleset] ENABLED=false` hides UI/API and skips evaluation.

Contracts: [rest-api](contracts/rest-api.md), [external-check](contracts/external-check.md), [git-hook-output](contracts/git-hook-output.md). Data: [data-model](data-model.md).
