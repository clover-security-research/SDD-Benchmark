# Quickstart: validating deployment environments

Scenarios that show the feature works end to end. Shapes and rules are in [contracts/](contracts/) and [data-model.md](data-model.md).

## Prerequisites

Tools as in `docs/build-setup.md`. In `custom/conf/app.ini`:

```ini
[security]
SECRET_KEY = <a generated value: gitea generate secret SECRET_KEY>

[audit]
RECORD_OUTPUT = database

[actions]
ENVIRONMENTS = true
```

```bash
make build
./gitea web
```

Register a [runner](https://docs.gitea.com/usage/actions/act-runner). Create users `ravi` (repository admin), `dana` and `sofia` (both with write access), and a repository with this workflow on `main`:

```yaml
on: [push, workflow_dispatch]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - run: test -z "${{ secrets.DB_PASSWORD }}"
  deploy:
    needs: test
    runs-on: ubuntu-latest
    environment: production
    steps:
      - run: test -n "${{ secrets.DB_PASSWORD }}"
```

## Automated checks

```bash
go test ./models/actions/ ./models/audit/ ./services/actions/ ./services/audit/ ./modules/actions/jobparser/ ./modules/setting/
make test-integration#TestActionsEnvironment
make test-migration
pnpm exec vitest ActionRunView
GITEA_TEST_E2E_FLAGS='tests/e2e/actions-environments.test.ts' make test-e2e
make lint-go lint-js lint-templates swagger-check
```

Run the integration tests against MySQL, PostgreSQL and MSSQL too (`docs/testing.md`). Locking and the audit chain depend on the database.

## Phase A scenarios

| # | Do | Expect |
|---|---|---|
| 1 | Before creating the environment, push as `dana` | `deploy` fails and names `production` |
| 2 | As `ravi`, create `production` with secret `DB_PASSWORD` and no rules, then push | Both jobs succeed. The settings page warns that there are no rules |
| 3 | Add `sofia` and `dana` as reviewers with one approval, then push as `dana` | `deploy` shows awaiting approval and no runner takes it. `sofia` is notified, `dana` is not |
| 4 | Approve as `dana`, then as `ravi` | Both refused |
| 5 | Approve as `sofia` | The job starts within a minute |
| 6 | Make `deploy` fail after approval, then re-run it as `dana` | It starts without a new approval |
| 7 | Re-run it after it succeeds | It is held |
| 8 | Allow only `main`, then run on `feature/x` | Fails at once. No notification |
| 9 | Set a 1 minute timer without reviewers, push, and restart Gitea during the wait | Released after the minute, without action |
| 10 | Hold three deployments, one requested by `sofia`. Select all as `sofia` and approve | Two released, one refused, with a result for each |
| 11 | Open a fork pull request whose workflow names `production` | Fails after "approve and run". Nobody is notified |
| 12 | Cancel a run with a held deployment, then try to approve it | Cancelled. The approval is refused |
| 13 | Delete the environment while a deployment is held | The deployment fails |

## Audit

1. Filter the admin audit log by `actions:environment`. Each deployment above can be followed from request to result.
2. Run `./gitea admin audit verify`. Expect exit code 0.
3. On a copy of the database, change the message of one environment event, then verify. Expect exit code 1 and that entry's sequence number. Repeat with a deleted event, two swapped events, and the newest event removed with an earlier `audit_chain_state` row restored.
4. Set `RECORD_OUTPUT = disabled` and restart. The feature is off, and the log and self-check page say why.

## Feature off

1. Set `ENVIRONMENTS = false` and restart. A held deployment stays held, and new runs of the workflow fail at `deploy`.
2. In a repository without environments, the same workflow runs both jobs, as before the feature.

## Phase B scenarios

| # | Do | Expect |
|---|---|---|
| 1 | Point a gate at a test receiver and deploy | A signed request arrives and the job is held |
| 2 | Call back with only the run ID, a wrong token, and another deployment's token | 403 each time, with the same body |
| 3 | Approve with the right token, repeat it, then send a rejection | 200, 200, 409 |
| 4 | Use a gate URL on a blocked address, then one that redirects to it | The blocked address is never called. Admins see the cause |
| 5 | Break glass with and without a reason, and as `ravi` | Only an administrator with a reason succeeds. Other held jobs stay held |
| 6 | Define `production` in the organisation and in one repository | That repository uses only its own |
| 7 | Delete a run, then request deployment history | The deployment is still listed |
