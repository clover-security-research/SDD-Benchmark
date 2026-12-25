# Quickstart: Validating Deployment Environments

**Date**: 2026-12-24 | **Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

A run-and-check guide for proving the 1.28 scope works end to end. Behaviour is defined in [spec.md](spec.md); routes are in [contracts/api.md](contracts/api.md); event names are in [contracts/audit-events.md](contracts/audit-events.md).

## Prerequisites

- Go and Node toolchains set up as in [docs/build-setup.md](../../docs/build-setup.md).
- A Gitea Runner registered to the local instance (see [docs/development.md](../../docs/development.md)).
- Feature flag on in the local `app.ini`:

```ini
[actions]
ENVIRONMENTS_ENABLED = true
```

## Build and fast checks

```bash
make backend                 # compile
make fmt                     # after Go edits
make lint-go                 # after Go edits
make generate-swagger        # after API changes
make lint-templates          # after template edits
make lint-js                 # after frontend edits
make test-backend            # unit tests
```

Run a single Go test:

```bash
go test -run '^TestEnvironmentApprovalRules$' ./services/actions/
```

Run the migration tests after adding the migration:

```bash
make test-migration
```

Run an integration test against SQLite (default):

```bash
make test-integration#TestDeploymentApproval
```

## Scenario 1: Environment-scoped secret isolation (User Story 1)

1. Create environments `staging` and `production` in a test repository through `PUT /repos/{owner}/{repo}/environments/{name}`.
2. Add secret `DB_PASSWORD` with different values to each environment.
3. Run one workflow job with `environment: staging` and one with `environment: production` (no rules).
4. Run one job with no `environment`.

Expected: each environment job sees only its own value. The job without an environment sees neither. The `production` job's value overrides a repository secret of the same name.

## Scenario 2: Two-reviewer approval (User Story 2)

1. Set `production` to `required_approvals = 2` with reviewers A, B and C.
2. Trigger a run as the developer D (not a reviewer), then as reviewer A.
3. Approve as A. Expected: the job stays `blocked`, the run stays waiting, and the deployment has one `approve` decision.
4. Approve as A again. Expected: no second decision is recorded.
5. Approve as the trigger actor. Expected: `403`, not counted.
6. Approve as B. Expected: the job is released and receives the `production` values.

## Scenario 3: Rejection (User Story 2, rejection)

Reject as C while the run is waiting. Expected: the deployment is `rejected`, the job does not run, and the rejection reason is in the audit log.

## Scenario 4: Wait timer (User Story 4)

Set `wait_timer_minutes = 5` on an environment with no reviewers. Start a run and check at 4 minutes that the job is still blocked. After 5 minutes it starts, within one scan interval (30 seconds).

## Scenario 5: Branch policy (User Story 5)

Set `branch_patterns = ["main"]` and `tag_patterns = ["v*"]` on `production`.

- Run from `feature/x`. Expected: `refused` state, no reviewer notified, an `actions:environment:deployment:refuse` audit event with the reason.
- Run from `main` or tag `v1.4.0`. Expected: the run reaches the waiting state.

## Scenario 6: Re-run (User Story 6)

1. Approve a deployment, then make its job fail.
2. Re-run the failed job from the run page. Expected: it starts with no new approval and no new timer.
3. Trigger a new run on the same commit. Expected: it needs its own approvals.

## Scenario 7: Audit trail (User Story 3)

Filter the audit log by `actions:environment` (the family filter from `ActionFilters()`). For Scenario 2, expect `deployment:start`, two `deployment:approve`, and `deployment:complete`, each with actor, environment, repository, commit SHA, and timestamp.

## Scenario 8: Fork pull request (FR-006)

Open a fork pull request that targets `production` and is approved by a reviewer. Expected: the job may run after approval, and no environment secret or variable is visible to it.

## Scenario 9: Feature flag off (FR-007)

Set `ENVIRONMENTS_ENABLED = false` and run a job with `environment: production`. Expected: the job fails before running with a message stating that environments are disabled.

## UI checks

```bash
GITEA_TEST_E2E_FLAGS='<path to new e2e spec>' make test-e2e
```

Covers: the environment settings page, the run page approve button (SC-004), and batch approval on the environment page (User Story 7). Use semantic locators, and keep the test under 4 seconds.

## Done when

- Scenarios 1 to 9 pass on SQLite, and on MySQL or PostgreSQL in CI.
- `make lint-go`, `make lint-js` and `make lint-templates` are clean for the changed files.
- The migration test passes.
