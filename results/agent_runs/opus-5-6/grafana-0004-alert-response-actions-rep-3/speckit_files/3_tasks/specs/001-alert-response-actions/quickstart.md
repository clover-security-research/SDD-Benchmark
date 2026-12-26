# Quickstart: Validating Alert Response Actions

Each scenario proves one user story end to end. Details are in the [contracts](./contracts/) and the [data model](./data-model.md).

## Setup

```bash
pnpm install --frozen-lockfile
make gen-go && make gen-feature-toggles
```

`conf/custom.ini`:

```ini
[feature_toggles]
alertingResponseActions = true

[unified_alerting.response_actions]
# Only for local testing: the recorder below runs on loopback.
allowed_destinations = 127.0.0.1
```

Start `make run` and `pnpm start`, and sign in at `http://localhost:3000` as `admin`/`admin`. Run any local HTTP recorder on port 9999 that prints requests and can return a chosen status or delay.

Create a rule on the TestData data source that you can switch between firing and normal, evaluated every 10 seconds.

## Automated checks

```bash
go test ./pkg/services/ngalert/responseactions/...
go test -run 'TestIntegrationResponseActions' ./pkg/tests/api/alerting/
pnpm exec jest --no-watch public/app/features/alerting/unified/components/response-actions
pnpm e2e:playwright e2e-playwright/alerting-suite/response-actions.spec.ts
```

Concurrency tests must also run on real databases, because locking differs:

```bash
make devenv sources=postgres_tests,mysql_tests
make test-go-integration-postgres
make test-go-integration-mysql
```

## Scenarios

### 1. Automatic run, once (story 1, SC-001, SC-002)

1. Create an HTTP action to `http://127.0.0.1:9999/launch` with a secure `Authorization` header. Press **Test**.
2. Attach it in Automatic mode and let the rule fire for at least 20 evaluations.
3. Let it recover and fire again.

**Expected**: the test shows the response and no token. The recorder gets one request per episode with a unique run identifier, within 5 seconds.

For replicas, `TestIntegrationResponseActionsHA` starts three servers on one database, using the setup of `high_availability_test.go`.

### 2. Hostile values and secrets (stories 1 and 2, SC-006)

1. Use `{{ .Labels.host }}` in the path and body, with label value `x/../../admin?y=` and a summary containing quotes.
2. Let the recorder echo the `Authorization` header.
3. Change the action's port without entering the token.

**Expected**: the path keeps its structure and the JSON stays valid. The echo is replaced by the placeholder in the run, the curl text and the logs. The change is refused until the token is entered.

### 3. Link without an account (story 3, SC-003)

1. Add a webhook contact point to the recorder and let the rule fire.
2. Open the **Silence 4h** URL from `responseLinks` in a private window. Enter a name and confirm. Confirm again.
3. Change one character of the token and open it.
4. Turn response links off for the org and use another link.

**Expected**: opening changes nothing. One 4-hour silence exists, attributed to an unverified name. The second confirmation shows the same silence. The altered link is "not valid", and the last one is refused.

### 4. Approval (story 4, SC-005)

1. Set quorum 2 and grant two other users `fixed:alerting.actions:approver`.
2. Request a run, then approve as the requester, twice as the first approver, then as the second.
3. Request another run and change the action's URL before approving.

**Expected**: the requester's approval does not count; the repeat says "Already approved by you"; the recorder gets one request, after the second approver. The second run is cancelled with an explanation.

### 5. Manual run and permissions (story 5)

Run a manual action from the instance menu as an Editor, double-clicking **Confirm**. Then call `POST …/runs` directly as a Viewer.

**Expected**: one run for the Editor; `403` for the Viewer.

### 6. Grafana actions (story 6)

1. Attach *Create silence* as a user, delete that user, and let the rule fire.
2. As an Editor, try to create a *Grafana API request* action.
3. As an admin, create one for `POST /api/annotations`, run it, grant the account the permission, and run it again. Then try `POST /api/serviceaccounts`.

**Expected**: the silence is created; the Editor is refused; the first request names the missing permission and the second succeeds; the last is refused whatever is granted.

### 7. Custom button (story 7)

Preview and then send the `responseLink` example from [notifications.md](./contracts/notifications.md#template-function-responselink-library), with and without a `region` label.

**Expected**: the preview link is a sample. The real silence has exactly one matcher and 8 hours. Without `region` the button is missing and the message still arrives.

### 8. Operations (story 8, SC-008)

1. Remove `allowed_destinations` and run the action, also through a redirect to `169.254.169.254`.
2. Set `max_runs_per_minute = 2` and fire 5 instances.
3. Kill Grafana while the recorder is holding a request.
4. Provision an action and attachment from files.
5. Fire 1,000 instances against a target that never answers, and compare `grafana_alerting_rule_evaluation_duration_seconds` with a run without actions.

**Expected**: no connection to blocked addresses; runs wait and none disappears; the interrupted run fails with an unknown outcome and is not re-sent; provisioned items are read-only in the UI; durations stay within 5%.
