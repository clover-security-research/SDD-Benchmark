# Quickstart: validating Deployment Environments & Approval Gates

How to prove the feature works once implemented. Interfaces are in [contracts/](./contracts/), tables and
states in [data-model.md](./data-model.md).

## Prerequisites

- A build of this branch: `make build` (see `docs/development.md`).
- In `custom/conf/app.ini`:

  ```ini
  [actions]
  ENABLED = true
  ENVIRONMENTS = true

  [audit]
  RECORD_OUTPUT = database
  ```

- Users: an instance administrator, a repository admin (*Ravi*), a developer with write access (*Dana*), two more users with write access (*Sofia*, *Tom*), and one registered runner. For story 7, an organisation that owns the repository.
- `TOKEN_*` below are personal access tokens with the `repository` scope.

## Automated checks

The tests named here are added by this feature. Integration tests use the mock runner in
`tests/integration/actions_runner_test.go`, so no real runner is needed.

```bash
# gate decisions, eligibility, carry-over, ref policy (unit)
go test -run '^TestEnvironment|^TestDeployment' ./models/actions/ ./services/actions/
go test -run '^TestParseEnvironment' ./modules/actions/jobparser/

# end to end against a database, with a mock runner
make 'test-integration#TestActionsEnvironment'
make 'test-integration#TestAPIRepoEnvironments'

# migration
make test-migration

# run page and settings (Playwright)
GITEA_TEST_E2E_FLAGS='tests/e2e/actions-environment.test.ts' make test-e2e

# after the change
make fmt && make lint-go && make lint-js && make lint-templates && make swagger-check
```

Expected: all pass; `TestActionsEnvironment` covers the scenarios below with `task.Secrets` and `task.Vars`
assertions on what the mock runner receives.

## Manual scenarios

### 1. Secret isolation (US1, SC-001)

1. As Ravi, create `staging` and `production` under *Settings → Actions → Environments*; add secret `DB_PASSWORD` with a different value to each.
2. As Dana, push a workflow with three jobs: `environment: staging`, `environment: production`, and none; each prints whether `secrets.DB_PASSWORD` is set.
3. **Expect**: the first two jobs see their own value (masked in the log); the third sees none; the environment pages list one deployment each.
4. As Dana, open the environment settings URL → **404**. `PUT …/environments/qa` with Dana's token → **403**.
5. Open a pull request from a fork whose workflow declares `environment: production` → the job **fails** with an explanation; no e-mail to reviewers.
6. Change a job to `environment: prodution` → the job **fails** naming the missing environment.

### 2. Required reviewers (US2, SC-006)

1. As Ravi, set `production` reviewers to Sofia, Tom and Dana, required approvals 2.
2. As Dana, push to `main`. **Expect**: the production job is `blocked`, its deployment `awaiting_approval`; Sofia and Tom receive an e-mail; the runner gets no task for it.
3. As Dana, approve → **refused** (own deployment). As a user with write access who is not a reviewer → **refused**.
4. As Sofia, approve twice → 1 of 2. As Tom, approve → the job starts and receives `DB_PASSWORD`.
5. Repeat and reject as Sofia → the job fails, the deployment is `rejected`, Dana is notified.
6. From a workflow step, call the review endpoint with `${{ secrets.GITEA_TOKEN }}` → **403**.

   ```bash
   curl -X POST -H "Authorization: token $TOKEN_SOFIA" -H 'Content-Type: application/json' \
     -d '{"state":"approved","comment":"ok"}' \
     "$GITEA/api/v1/repos/org/app/environments/production/deployments/$ID/reviews"
   ```

### 3. Audit trail (US3, SC-002, SC-003)

As the instance administrator, open *Site administration → Monitoring → Audit logs*, filter action `actions:environment`.
**Expect**: for the deployment of scenario 2, `…deployment:start`, two `…:approve`, `…:release` (reason `approved`, both approvers) and `…:complete`, each with environment, repository, commit and time; the secret entries name `DB_PASSWORD` without a value.

### 4. Wait timer and ref policy (US4)

1. Set `production` to allow `main` and `release/*`, wait timer 1 minute, no reviewers.
2. Push to `feature/x` → the job **fails** immediately with the policy explanation.
3. Push to `main` → held for one minute, then released without anyone acting.

### 5. Re-run (US5)

1. With one required reviewer, approve a deployment whose job then fails.
2. Re-run the failed job → runs without a new approval; audit shows `…:carryover` naming the approver and who re-ran.
3. Change the wait timer, re-run again → held.
4. Re-run a successful deployment → held.

### 6. External gate (US6)

1. Start a receiver that prints requests, add its host to `[security] ALLOWED_HOST_LIST` if it is local, and set it as the gate of `production`.
2. Push to `main`. **Expect**: one request as in [contracts/external-gate.md](./contracts/external-gate.md) with a valid `X-Gitea-Signature`.
3. Post a decision without the token, then with a token from another deployment → **403** each, and a `…:gate:refuse` audit entry.
4. Post `approved` with the right token → **204**; the deployment is released once the other rules are met. Post again → **403**.
5. Point the gate at a host the outbound policy forbids → the deployment is `rejected` (`gate_undeliverable`); nothing is sent.

### 7. Organisation environment (US7)

Create `production` under the organisation's settings with a reviewer and a secret. In a repository without its own `production`, the job is gated by it and receives its secret. Create a repository `production` → later jobs use that one and no longer receive the organisation's secret.

### 8. Break-glass (US8)

With a deployment awaiting approval, as the instance administrator choose *Bypass protection rules* and give a reason → the job starts; a second held deployment in the same run stays held; audit shows `…:breakglass` with the reason; reviewers and repository admins are e-mailed. As Ravi, the control is absent and the endpoint answers **403**.

### 9. Feature switch (SC-009)

Set `ENVIRONMENTS = false` and restart. **Expect**: environment pages and API answer 404; a workflow with `environment: production` runs as before the feature and receives no environment secret; a deployment that was awaiting approval is still not handed to a runner.
