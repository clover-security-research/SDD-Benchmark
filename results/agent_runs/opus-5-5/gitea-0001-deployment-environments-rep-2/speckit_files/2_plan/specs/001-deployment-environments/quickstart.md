# Quickstart: validating Deployment Environments

This guide checks that the feature works end-to-end. Behaviour is defined in [contracts/](contracts/) and [data-model.md](data-model.md).

## Prerequisites

- Build: `make build`. See `make help` for the targets.
- Local `custom/conf/app.ini`:

  ```ini
  [actions]
  ENABLED = true
  ENVIRONMENTS = true
  PENDING_DEPLOYMENT_TIMEOUT = 720h

  [audit]
  RECORD_OUTPUT = database
  RETENTION_DAYS = 0
  ```

- A registered runner: either `gitea-runner`, or in tests the `mockRunner` helper in `tests/integration/actions_runner_test.go`.
- Users:
  - `ravi`: repository admin;
  - `dana`: write access, member of team `release-approvers`;
  - `sofia`: read access;
  - `eve`: write access, not a reviewer;
  - an instance admin.

## Automated checks

| Area | Command | What it proves |
|---|---|---|
| Parser | `go test -run '^TestParseEnvironment' ./modules/actions/jobparser/` | String and mapping forms, expressions preserved in the payload |
| Secret isolation | `go test -run '^TestGetSecretsOfTask' ./models/secret/` | Jobs without an environment never get environment secrets; precedence env > repo > org (US1, FR-008) |
| Gate evaluation | `go test -run '^TestEvaluateDeployment' ./services/actions/` | Self-review, non-reviewer, team de-duplication, revoked reviewer, quorum, branch and tag matching, fork rejection |
| Abandoned-job exclusion | `go test -run '^TestCancelAbandonedJobs' ./services/actions/` | Held deployment jobs are not cancelled after `ABANDONED_JOB_TIMEOUT` |
| Migration | `make test-migration` | New tables and columns, rebuilt unique indexes |
| Integration | `make test-integration#TestActionsEnvironment` | US1–US6 flows with the mock runner (see the scenarios below) |
| API | `make test-integration#TestAPIActionsEnvironment` | Contract shapes, permissions, job token refusal (US10) |
| E2E | `GITEA_TEST_E2E_FLAGS='tests/e2e/actions-environments.test.ts' make test-e2e` | Settings creation (SC-004), review panel approve and reject |
| Lint | `make lint-go lint-js lint-templates`, `make generate-swagger && make swagger-check` | |

## Manual scenarios

Use this workflow, `.gitea/workflows/deploy.yml`:

```yaml
on: [push]
jobs:
  plain:      {runs-on: ubuntu-latest, steps: [{run: 'echo "[${{ secrets.DB_PASSWORD }}]"'}]}
  staging:    {runs-on: ubuntu-latest, environment: staging,    steps: [{run: 'echo "[${{ secrets.DB_PASSWORD }}]"'}]}
  production: {runs-on: ubuntu-latest, environment: production, needs: staging, steps: [{run: 'echo "[${{ secrets.DB_PASSWORD }}]"'}]}
```

Log output is masked, so compare `${{ secrets.DB_PASSWORD != '' }}` or the mock runner's `task.Secrets` in tests.

1. **Isolation (US1)**
   - As `ravi`, create `staging` and `production` under Settings → Actions → Environments, each with a different `DB_PASSWORD`. Add a repository secret `DB_PASSWORD`.
   - Push.
   - Expected:
     - `plain` gets the repository value.
     - `staging` and `production` each get their own value.
     - The edit page shows only the secret names.
2. **Unknown environment (US1.4)**: change `production` to `prod` and push. Expected: the job fails with `Environment "prod" not found`, and no environment is created.
3. **Reviewers (US2)**
   - Set `production` to reviewers {`sofia`, team `release-approvers`} with N=1. Push as `dana`.
   - Expected:
     - `production` shows "Waiting for approval", and the runner gets no task.
     - `sofia` and the team members get an in-app notification and an email.
     - `dana`'s Approve button is disabled with the self-review reason.
     - `eve` is refused.
     - When `sofia` approves, the job runs with the `production` secret.
4. **Reject (US2.5)**: push again and reject as `sofia` with a comment. Expected: the job fails and its dependents are skipped.
5. **Branch policy (US4)**
   - Allow branch `main` and tag `v*`. Push branch `feature/x`. Expected: the job fails at once with "not allowed" and is never offered for review.
   - Push tag `v1.0.0`. Expected: the job is held for review.
6. **Wait timer (US5)**: set a 1-minute timer and no reviewers. Expected: the job starts 60–120 s after it reached the gate.
7. **Re-run (US6)**: re-run an approved deployment that failed. Expected: it is held again, and the panel links to the previous deployment.
8. **Audit (US3)**: open Settings → Audit log and filter by `actions:environment`. Expected: create, rule, secret, request, hold, approve, reject, start and complete events, each with the actor, commit SHA, run and attempt, and no secret values.
9. **Flag off (FR-001)**: set `ENVIRONMENTS = false` and restart. Expected:
   - the settings entry and API routes return 404;
   - `environment:` jobs run as before, without environment secrets.
10. **Job token (US10.2)**: from a workflow step, `curl -X POST -H "Authorization: token $GITEA_TOKEN" $GITHUB_API_URL/repos/o/r/actions/runs/$GITHUB_RUN_ID/pending_deployments -d '{"environment_ids":[1],"state":"approved"}'`. Expected: 403.
