# Quickstart: validating Deployment Environments

This guide covers running and validating the feature end-to-end. Contracts: [workflow-syntax](contracts/workflow-syntax.md), [rest-api](contracts/rest-api.md), [gate-webhook](contracts/gate-webhook.md), [audit-events](contracts/audit-events.md), [web-ui](contracts/web-ui.md). Entities: [data-model](data-model.md).

## Prerequisites

- A Gitea dev build (`make build`) with SQLite.
- The following settings in `custom/conf/app.ini`:

  ```ini
  [actions]
  ENABLED = true
  ENABLE_ENVIRONMENTS = true

  [audit]
  RECORD_OUTPUT = database
  RETENTION_DAYS = 92        ; quarterly audits (US3)

  [webhook]
  ALLOWED_HOST_LIST = external,127.0.0.1   ; only for the local gate receiver in scenario 6
  ```

- A registered runner (`gitea-runner`), or the mock runner used by `tests/integration`.
- Users: `ravi` (repository admin), `dana` (writer), `sofia` (member of org team `release-approvers`), `eli` (fork owner), plus a site admin.

## Automated checks

```bash
go test -run '^TestEnvironment' ./models/actions/ ./services/actions/   # gate, eligibility, release rule, ref policy, precedence
go test -run '^TestJobParserEnvironment$' ./modules/actions/jobparser/
make test-integration#TestActionsEnvironment                          # tests/integration/actions_environment_test.go
make test-integration#TestAPIActionsEnvironment                       # tests/integration/api_actions_environment_test.go
GITEA_TEST_E2E_FLAGS='tests/e2e/actions-environment.test.ts' make test-e2e
make test-migration
make lint-go lint-js lint-templates && make generate-swagger && make swagger-validate
```

## Manual scenarios

Each scenario lists its expected outcome. `workflow` refers to the sample in [workflow-syntax.md](contracts/workflow-syntax.md), plus one job with no `environment`.

1. **Secret isolation (US1)**
   - Steps: create `staging` and `production` with differently valued `DB_PASSWORD`, then push.
   - Expected:
     - each environment job prints its own masked value;
     - the job with no environment gets an empty value;
     - `environment: prodution` fails with "not defined";
     - a fork PR from `eli` fails without secrets;
     - the settings page and `GET …/environments/production/secrets` show names only.
2. **Approval (US2)**
   - Steps: set production to 1 approval from `release-approvers`, then push as `dana`.
   - Expected:
     - `deploy-prod` shows "Waiting for deployment approval" and no runner picks it up;
     - `sofia` receives a mail;
     - an approval by `dana` is refused (self-approval), as is one by a non-reviewer writer;
     - an approval by `sofia` releases the job;
     - the run page lists the approval;
     - with N=2, a second approval by `sofia` keeps the job held.
   - Batch: three held runs approved from `/actions/environments/production` are recorded separately, and the run `sofia` triggered is reported as skipped.
3. **Audit (US3)**
   - Steps: as site admin, open `/-/admin/audit_logs`, filter by `actions:environment` and then by `run_id`, and export the result.
   - Expected:
     - there are entries for request, approve and complete;
     - secret entries contain names only;
     - there is no token or secret value anywhere in the export (`grep` the JSONL).
4. **Ref policy and timer (US4)**
   - Steps: set the policy to `main`, `release/*` and the timer to 2 minutes for the test.
   - Expected:
     - a push to `feature/x` fails at once and nobody is mailed;
     - a run on `main` with an approval at minute 0 starts no earlier than minute 2, and within 30s after it;
     - cancelling a held run marks the deployment `cancelled`.
5. **Re-run (US5)**
   - Steps: fail an approved deployment, then re-run the job as `dana`.
   - Expected:
     - the re-run is held again and shows "re-run requested by dana", the original approvers and a compare link;
     - `dana` cannot approve it.
6. **External gate (US6)**
   - Steps: run a local receiver (e.g. `python3 -m http.server`-style script) that logs the body and verifies `X-Gitea-Signature-256`.
   - Expected:
     - posting the callback with no, wrong or reused token returns 404 and logs a `gate_refused` audit entry;
     - posting with the issued token and `approved` releases the job;
     - saving a gate URL `http://169.254.169.254/` is refused by the outbound policy;
     - an unreachable URL fails the deployment after 3 attempts.
7. **Break-glass (US7)**
   - Steps: hold a deployment.
   - Expected:
     - break-glass as `ravi` (repository admin) gets 403;
     - break-glass as site admin without a justification gets 422;
     - with a justification, the job runs, reviewers are mailed, and a `break_glass` audit entry has the justification;
     - a policy-failed deployment offers no break-glass.
8. **Organisation environments and API (US8)**
   - Steps: define org `production` and deploy from two repositories, then add a repository `production` to one of them.
   - Expected:
     - the repository with its own `production` gets only its own secrets;
     - `GET /api/v1/repos/{o}/{r}/actions/deployments` lists commit, creator, decisions, gate state, result and times;
     - `POST …/actions/runs/{run}/pending_deployments` from `dana` gets 403.
9. **Disabled (edge case)**
   - Steps: set `ENABLE_ENVIRONMENTS = false` and restart.
   - Expected:
     - the environment pages and API return 404;
     - jobs with `environment:` run with repository and organisation secrets only.
