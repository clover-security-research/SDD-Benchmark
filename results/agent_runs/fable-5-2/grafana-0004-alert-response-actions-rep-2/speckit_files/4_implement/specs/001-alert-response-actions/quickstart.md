# Quickstart: Validating Alert Response Actions

**Feature**: `001-alert-response-actions` | Contracts: [contracts/](./contracts/) | Data: [data-model.md](./data-model.md)

A run guide for proving the feature works. It contains no implementation.

## Prerequisites

- Go and Node versions as pinned in `go.mod` and `.nvmrc`; `pnpm install --frozen-lockfile`.
- `conf/custom.ini`:

  ```ini
  [feature_toggles]
  alertingResponseActions = true

  [unified_alerting.response_actions]
  # Local targets are loopback, which is denied by default.
  allowed_hosts = 127.0.0.1
  ```

- A local HTTP target that prints what it receives, listening on `127.0.0.1:9911` (any request-echo tool).
- `make run` (backend, `localhost:3000`, `admin`/`admin`) and `pnpm start` (frontend).
- Users: one Admin, two Editors, one Viewer. A folder with a Grafana-managed rule that fires on demand (TestData data source, `for: 0s`).

## Automated checks

```bash
# Backend unit tests
go test ./pkg/services/ngalert/actions/...
go test -run 'ResponseAction|ActionRun|ResponseLink' ./pkg/services/ngalert/api/ ./pkg/services/ngalert/schedule/ ./pkg/services/ngalert/accesscontrol/

# Store behaviour on every supported database (episode ledger, claims, approvals)
make devenv sources=postgres_tests,mysql_tests
go test -run 'TestIntegration.*(ActionRun|ActionEpisode|ActionApproval)' ./pkg/services/ngalert/actions/store/

# Frontend
pnpm exec jest --no-watch public/app/features/alerting/unified/components/response-actions
pnpm exec jest --no-watch public/app/features/alerting/unified/components/rule-editor/ResponseActionsStep.test.tsx

# Static checks
make lint-go && pnpm lint && pnpm typecheck
```

Expected: all pass.

## Scenario 1 — Create, test, attach, run automatically (US1)

1. As an Editor open **Alerting → Actions → New action**. Type HTTP, `POST http://127.0.0.1:9911/jobs/{{ .Labels.instance }}`, header `X-Token` marked secure with a value, JSON body using a label.
2. Save, reopen: the secure value is shown as set, not readable.
3. **Test** with the sample instance: the target prints one request; the result shows status, headers and body with `X-Token` masked.
4. Edit the rule, **Response actions** step: attach the action, mode Automatic. Save.
5. Make the rule fire. Expected: exactly one request at the target for the instance, however long the rule keeps firing. Resolve and fire again: one more.
6. Negative: give an alert label the value `a/../../admin?x=` and fire. Expected: the path segment arrives escaped; host and path structure are unchanged.
7. Negative: change the URL to `http://{{ .Labels.host }}:9911/` without allowed destinations. Expected: save refused. Add destination `http` / `127.0.0.1` / `9911`: save asks for the secure value again. Fire with `host=169.254.169.254`: nothing sent, run failed with `destination_not_allowed_by_action`.

## Scenario 2 — Run record (US2)

1. Point the action at a path that answers 404 and fire. Open the run from the rule's **Runs** tab, the instance timeline and **Alerting → Actions → Runs**.
2. Expected: request, response, error and duration are shown; `X-Token` is a placeholder everywhere; **Copy as curl** reproduces the request with the placeholder.
3. As the Viewer: the run is readable; no Run, Test, Edit or Approve control exists. As a user without access to the folder: `GET /api/v1/alerting/action-runs/{uid}` returns 404.

## Scenario 3 — Manual run (US3)

1. Attach an action in Manual mode. On the firing instance choose **Run action**, confirm.
2. Expected: one run, trigger `manual`, the Editor as requester.
3. As the Viewer: no **Run action** control; `POST /api/v1/alerting/rules/{ruleUid}/actions/{actionUid}/run` returns 403.
4. `POST` the same route for an action that is not attached, or with an unknown instance: 400, nothing received by the target.

## Scenario 4 — Acknowledge and silence from a link (US4)

1. Send the rule's notifications to a webhook contact point aimed at the local target; fire the rule; copy `responseLinks.silence4h` from the payload.
2. `curl` the link (GET) three times. Expected: no silence exists.
3. Open it in a browser with no Grafana session, press **Confirm**. Expected: a four-hour silence matching only that instance; the page says so; the timeline shows it.
4. Confirm again: no second silence.
5. Change one character of the token, and separately append `?d=999999`. Expected: the first is refused, the second has no effect on the duration.
6. Set link mode to **Off** in **Alerting → Settings**. Expected: the old link is refused; new notifications have no buttons.

## Scenario 5 — Approval (US5)

1. As Admin mark an action **Requires approval**, quorum 2. Grant approval permission to Editor B and Editor C.
2. Editor A starts a manual run: state *Pending approval*, nothing received by the target.
3. A approves: refused. B approves twice: counted once, second attempt shows "Already approved by you". Edit the action's body now.
4. C approves. Expected: the target receives exactly one request with the body B and C were shown, not the edited one.
5. Start another run and reject it: *Rejected*, never sent. Start another and wait past expiry (or shorten the clock in tests): *Expired*.
6. As an Editor without approval permission try to switch off **Requires approval**: refused.

## Scenario 6 — Grafana actions (US6)

1. Create a *Pause rule* action as an Editor, attach it in Automatic mode, fire. Expected: the rule is paused; the run is recorded.
2. Disable that Editor's account, unpause, fire again. Expected: it still runs.
3. As an Editor try to create a *Grafana API request* action: refused. As Admin, try to grant the actions identity `users:write` in settings: refused.

## Scenario 7 — Operator controls (US7)

1. Set `max_runs_per_minute = 2`, fire a rule with five instances. Expected: two requests at the target; three runs failed with `rate_limited`.
2. Remove `allowed_hosts`, fire. Expected: nothing sent; runs failed with `destination_denied_by_operator`.
3. Turn the toggle off and restart. Expected: no action runs, no buttons, action pages and routes answer 404, old links are refused, rules evaluate and notify as before.

## High-availability check (SC-002, SC-003)

Run three replicas against one PostgreSQL database with alerting HA peers configured. Fire a rule with many instances repeatedly and compare the request count at the target with the number of firing episodes: they must be equal. Approve one pending run from two replicas at the same moment: one execution.
