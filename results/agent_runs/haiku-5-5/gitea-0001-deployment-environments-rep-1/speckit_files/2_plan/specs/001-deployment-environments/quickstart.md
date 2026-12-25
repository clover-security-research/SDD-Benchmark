# Quickstart: validating Deployment Environments

Run these after implementation to confirm the feature works end to end. Commands come from `make help` and `AGENTS.md`.

## Prerequisites

- Go and Node toolchains as in `docs/development.md`. Run `make help` to list targets.
- A local Gitea build with the switch on:

  ```ini
  [actions]
  ENVIRONMENTS_ENABLED = true
  ```

- At least one runner registered, so the job steps can run.
- Three users: `admin` (repository admin), `dana` (write access, triggers runs), `sofia` (write access, configured reviewer). `dana` is also a reviewer in step 5.

## 1. Build and lint what changed

```bash
make backend
make fmt
make lint-go
make lint-js
make lint-templates
make generate-swagger   # after API changes
```

Expected: all succeed.

## 2. Unit tests

```bash
go test -run '^TestEnvironment' ./models/actions/
go test -run '^TestEnvironmentSecretInjection' ./models/secret/
go test -run '^TestParseJobEnvironment' ./modules/actions/jobparser/
go test -run '^TestGateEnvironment' ./services/actions/
pnpm exec vitest web_src/js/components/ActionDeploymentReview
```

These test names are placeholders for the tests the tasks will add; adjust them to the names actually written. Expected: pass.

## 3. Secret isolation (User Story 1, SC-001)

1. As `admin`, create environments `production` and `staging`, each with secret `DB_PASSWORD` and different values.
2. Push a workflow with three jobs: `environment: production`, `environment: staging`, and no environment. Each job echoes whether `DB_PASSWORD` is set and prints its length (never the value).
3. Expected: production sees its value; staging sees its own; the job with no environment sees none. Run page shows no secret value.

## 4. Approval gate (User Story 2, SC-002, SC-003)

1. As `admin`, set `production` with required reviewer `sofia` and N = 1.
2. As `dana`, trigger a run targeting `production`.
3. Expected: the job is blocked, its deployment is `waiting_reviewers`, and `sofia` is notified. No secret has been injected (the job has no task).
4. As `dana`, call `POST /repos/{owner}/{repo}/actions/deployments/{id}/approve`. Expected: `403`, reason `trigger_user`, no decision row.
5. As `sofia`, approve. Expected: job starts; decision row and `actions:environment:deployment:approve` audit entry show `sofia`, the commit and the time.
6. Repeat step 5. Expected: `200`, no second decision row.

## 5. Two approvals and rejection (User Story 2, scenarios 3 and 5)

1. Set N = 2 with reviewers `sofia` and `ravi`. Trigger a run. Approve as `sofia` only. Expected: job still blocked.
2. Reject as `ravi`. Expected: deployment `rejected`, job `failure`, reason names `ravi`, `production` and the commit, and no secrets were injected.

## 6. Batch approval (User Story 3, SC-009)

1. Create three waiting runs on `production`. As `sofia`, call `POST /repos/{owner}/{repo}/environments/production/deployments/approve` with two IDs, one of which was triggered by `sofia`.
2. Expected: one approved, one listed in `skipped` with reason `trigger_user`, third still waiting.

## 7. Wait timer and branch policy (User Story 4, SC-007)

1. Set `production` with `wait_minutes: 10`, `branch_patterns: ["main"]`, `tag_patterns: ["v*"]`, no reviewers.
2. Trigger from `main`. Expected: job starts no earlier than 10 minutes later (timer cron runs every minute).
3. Trigger from `feature/x`. Expected: job fails at the environment with a clear reason; no secret injected.

## 8. Re-run without re-approval (User Story 5, SC-005)

1. Approve a run for `production` at commit X. Force the deploy job to fail, then re-run the failed job at the same commit.
2. Expected: the new deployment is `approved` with `approved_from_id` set, no new approval request.
3. Change the workflow file in a new commit and re-run. Expected: a new deployment waits for approval again (FR-022).

## 9. Fork pull request (SC-006)

1. Open a pull request from a fork whose workflow declares `environment: production`.
2. Expected: the job receives no environment values, cannot be approved (`403`, `fork_pull_request`), and fails if `production` has protection rules.

## 10. Audit (User Story 7, SC-004, SC-010)

1. As `admin`, open the audit log and filter by `actions:environment`.
2. Expected: create, update, secret add or remove (names only), deployment start, approve, reject and complete entries for the runs above, each with actor, environment, repository, commit and time.

## 11. Switch off (FR-038)

1. Set `ENVIRONMENTS_ENABLED = false`, restart.
2. Expected: Environments settings entry hidden; environment routes return `404`; a run that declares `environment:` shows one log line that environments are disabled and gets no environment values.

## Tests to run

```bash
make test-integration#TestActionsEnvironment
make test-integration#TestAPIRepoEnvironments
GITEA_TEST_E2E_FLAGS='tests/e2e/repo-settings.test.ts' make test-e2e
```

Expected: pass, each integration test under 2 s and the e2e test under 4 s (AGENTS.md).
