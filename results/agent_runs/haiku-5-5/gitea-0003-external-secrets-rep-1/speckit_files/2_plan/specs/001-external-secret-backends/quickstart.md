# Quickstart: validating External Secret Backends

**Feature**: `001-external-secret-backends` | **Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

This guide runs the feature end to end against a fake Vault and a fake AWS endpoint. It does not need a real backend. Contracts are in [contracts/](contracts/); data is in [data-model.md](data-model.md). Replace `<...>` placeholders with values from `tasks.md` once it exists.

## Prerequisites

- Go toolchain matching `go.mod`, Node and pnpm, and Git LFS (see `docs/build-setup.md`).
- Local SQLite database (default for tests; no service needed).
- Instance switch on for local runs: `[actions] EXTERNAL_SECRETS_ENABLED = true` in a local `app.ini` (research Decision 8).

## Build and list targets

```bash
make help
make build
```

## Scenario 1: resolve a reference without storing it (US1, FR-008 to FR-012)

1. Start a fake Vault that serves `kv/data/services/billing` with key `db_password`.
2. As an organization owner, create a Vault connection with AppRole material and a `selected_repos` policy that includes the test repository (contracts/management-api.md).
3. Run a job whose step prints `${{ secrets.ext('prod-vault', 'kv/data/services/billing', 'db_password') }}`.

Expected: the step receives the value, the value is masked in logs, no stored secret is created (check organization secrets list), and the job summary lists the reference with `miss`.

Test command (single test, once it exists):

```bash
go test -run '^<TestResolveReferenceWithoutStoring>$' ./services/secretbackend/
```

## Scenario 2: unresolvable reference fails before any step (US1-3, FR-010, FR-012)

Reference a missing key. Expected: the job fails before any step runs. The message names connection, path, and key, and contains no value.

## Scenario 3: policy denies before any backend call (US3-1, SC-001)

Reference the connection from a repository not in the policy. Expected: the same error as for an unknown connection (FR-016), and the fake backend records zero requests.

## Scenario 4: fork pull requests get nothing (US4, SC-005)

Trigger a `pull_request` and a `pull_request_target` run from a fork that references an external secret and requests passthrough. Expected: both jobs fail before any step runs, with zero backend requests and zero tokens or leases.

Test command:

```bash
go test -run '^<TestForkRunsDenied>$' ./services/actions/
```

## Scenario 5: rotation and disable (US5, SC-003, SC-004)

1. Resolve a reference, rotate the value in the fake backend, wait past the cache TTL (configure a short TTL in the test), and start a new job. Expected: the new value.
2. Disable the connection and start a job. Expected: no value from that connection.

Prefer a deterministic condition (a fake clock or a test hook for the cache) over `sleep`, per `AGENTS.md`.

## Scenario 6: leases (US6, FR-026, FR-027)

Resolve a leased Vault credential. Expected: renewal during the run, release when the job ends in any state, and cancellation of the job when renewal fails.

## Scenario 7: passthrough (US7, FR-029 to FR-031)

1. Request passthrough on a connection without it enabled. Expected: refused.
2. Enable it without acknowledgement. Expected: `422`.
3. Enable it with acknowledgement and run a permitted job. Expected: a Vault token that is masked and revoked at job end.

## Scenario 8: audit and summary (US8, SC-006, SC-010)

After the scenarios above, check that the audit trail shows each resolution, denial, and connection change with actor and time, and that no value appears in logs, summaries, or the audit trail. Search the test output for the fake secret value; expected: zero matches.

## Scenario 9: feature switch off (FR-036)

Turn the switch off. Expected: references fail with the "not enabled" message, and the management page and endpoints are not available.

## Test suites

```bash
make test-backend                       # unit tests
make test-integration                   # integration tests against SQLite
GITEA_TEST_E2E_FLAGS='<filepath>' make test-e2e   # one e2e file, for the management page
make test-migration                     # migration 370
```

Lint what changed (per `AGENTS.md`): `make fmt`, `make lint-go`, `make lint-templates`, and `make generate-swagger` after API changes.
