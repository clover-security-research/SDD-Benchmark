# Quickstart: Validating Deployment Environments & Approval Gates

How to prove the feature works. Contracts: [contracts/](contracts/). Data model: [data-model.md](data-model.md).

## Prerequisites

- A build of this branch: `make build`
- `app.ini`:

  ```ini
  [actions]
  ENABLED = true
  ENVIRONMENTS = true

  [audit]
  RECORD_OUTPUT = database
  ```

- Users: `ravi` (repository admin), `dana` (write access), `sofia` (write access), `eli` (no access, owns a fork), `admin` (instance administrator).
- A repository `org/app` with Actions enabled and one registered runner (the automated tests use the mock runner from `tests/integration`, so none is needed there).

## Automated checks

```bash
# unit tests of the gate, eligibility, branch policy, re-run rule and secret resolution
go test -run 'Environment|Deployment' ./models/actions/ ./models/secret/ ./services/actions/ ./modules/actions/jobparser/

# audit: required recording and the actions:environment family
go test -run 'RecordRequired|ActionFilters' ./services/audit/ ./models/audit/

# end-to-end through the HTTP and runner APIs
make 'test-integration#TestActionsEnvironment'
make 'test-integration#TestAPIActionsEnvironment'

# schema
make test-migration

# run page panel
pnpm exec vitest ActionRunView
GITEA_TEST_E2E_FLAGS='tests/e2e/actions-environment.test.ts' make test-e2e

# before submitting
make fmt && make lint-go && make lint-js && make lint-templates && make generate-swagger && make swagger-validate
```

Expected: all pass. `TestActionsEnvironment` holds one subtest per scenario below.

## Manual scenarios

Workflow used throughout, `.gitea/workflows/deploy.yml`:

```yaml
on: [push, pull_request, workflow_dispatch]
jobs:
  staging:
    runs-on: ubuntu-latest
    environment: staging
    steps: [{run: 'echo "$P"', env: {P: '${{ secrets.DB_PASSWORD }}'}}]
  production:
    runs-on: ubuntu-latest
    environment: production
    steps: [{run: 'echo "$P"', env: {P: '${{ secrets.DB_PASSWORD }}'}}]
  plain:
    runs-on: ubuntu-latest
    steps: [{run: 'echo "$P"', env: {P: '${{ secrets.DB_PASSWORD }}'}}]
```

### 1. Secret isolation (user story 1, SC-001)

1. As `ravi`, create `staging` and `production` under Settings → Actions → Environments; give each a secret `DB_PASSWORD` with a different value; set a repository secret `DB_PASSWORD` with a third value.
2. Push to `main`.

Expected: each job's masked output corresponds to its own level (check with a step that compares against a known hash); `plain` sees the repository value. The secret value cannot be displayed anywhere. As `dana`, the Environments settings page answers 404. A job with `environment: prodution` fails with a message naming the missing environment. A pull request from `eli`'s fork fails both environment jobs with the untrusted-run message and notifies nobody.

### 2. Required reviewers (user story 2, SC-004)

1. As `ravi`, make `sofia` and `dana` reviewers of `production`, one approval.
2. As `dana`, push to `main`.

Expected: `production` is blocked and does not reach the runner; `staging` runs. `sofia` gets a mail. On the run page `dana` sees "you triggered this run" instead of Approve. `sofia` sees commit, workflow, environment, trigger user, rule state and the changes link, approves, and the job starts with the production secret. Repeat and reject: the job fails as rejected and a later approval is refused.

### 3. Audit trail (user story 3, SC-002, SC-003)

Open the repository's audit log and filter by `actions:environment`.

Expected: the events listed in [contracts/audit-events.md](contracts/audit-events.md) for scenarios 1 and 2, each with actor, environment, level, commit and time, no secret value. Every released deployment has a `release`, `carryover` or `breakglass` entry.

### 4. Wait timer and branch policy (user story 4)

1. Add branch patterns `main` and `release/*` and a one-minute timer to `production`.
2. Push to `feature/x`, then to `main`, and approve at once.

Expected: the `feature/x` job fails immediately with the branch message and nobody is notified. The `main` job starts within a minute after the timer ended, and the run page shows both rules with the remaining time.

### 5. Re-run (user story 5)

1. Make the production job fail after approval; re-run failed jobs as `dana`.
2. Change the timer, re-run again.
3. Re-run a production job that succeeded.

Expected: 1 proceeds without approval and the audit log has a `carryover` entry naming `sofia` and `dana`; 2 and 3 are held, and `dana` cannot approve.

### 6. API (user story 6)

Repeat scenarios 1, 2 and 4 with the calls in [contracts/rest-api.md](contracts/rest-api.md).

Expected: same results and audit entries; secret values are never returned; a call to `POST .../pending_deployments` with a job's own token answers 403.

### 7. External gate (user story 7, SC-010)

1. Start a local receiver and add its host to `[webhook] ALLOWED_HOST_LIST`; set it as the gate of `production`.
2. Push to `main`; answer the callback with the received credential.

Expected: the receiver gets the request in [contracts/external-gate.md](contracts/external-gate.md); `approved` releases, `rejected` ends the deployment. A callback without the credential, with a used one, or with the credential of another deployment answers 401, changes nothing and leaves a `gate:refuse` entry. Saving `http://127.0.0.1:1/` as gate URL without allow-listing it is refused.

### 8. Organisation environment (user story 8)

As an organisation owner, create `production` in the organisation with a secret and a reviewer; delete the repository's `production`.

Expected: the job is gated by the organisation's rules and receives its secret after release. `ravi` sees the rules read-only. Re-creating a repository `production` makes only the repository's rules and secrets apply; settings and audit entries show the level.

### 9. Break-glass (user story 9)

With a deployment held by a reviewer and a timer, open the run page as `admin`, choose break-glass and enter a reason.

Expected: the job starts; the audit entry names the administrator, the reason and the bypassed rules; reviewers and repository admins get a mail. `ravi` has no such control and the API answers 403. An empty reason and an ended deployment are refused.

### 10. Switch off (SC-011)

Set `ENVIRONMENTS = false` and restart.

Expected: the workflow runs as it did before the feature existed, no job receives an environment secret, the settings pages answer 404, and the environments are still there after switching back on.
