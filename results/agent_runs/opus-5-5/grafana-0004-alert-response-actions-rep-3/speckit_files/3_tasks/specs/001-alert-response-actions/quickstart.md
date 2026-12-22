# Quickstart: Validating Alert Response Actions

**Feature**: `001-alert-response-actions` | **Plan**: [plan.md](./plan.md)

This guide walks through end-to-end checks that prove the feature works. It does not describe how to build the feature. Endpoint and field details are in [contracts/](./contracts/) and [data-model.md](./data-model.md).

## Prerequisites

- Go (version from `go.mod`), Node (version from `.nvmrc`), pnpm, and GCC for SQLite.
- `conf/custom.ini`:

  ```ini
  [feature_toggles]
  alertingResponseActions = true

  [unified_alerting.response_actions]
  enabled = true
  max_executions_per_minute = 60
  link_validity = 168h
  ```

- A test HTTP endpoint that records requests. For example, run `python3 -m http.server`-style echo, or use the stub described in the integration tests (`httptest`). Note its host and port; they go into the action's `allowedDestinations`.
- Optional, for chat buttons: a Slack incoming webhook or a webhook contact point pointed at the echo server.

## Run

```bash
make run            # backend on http://localhost:3000 (admin/admin)
pnpm start          # frontend dev server
```

## Automated checks

```bash
# Backend unit tests
go test ./pkg/services/ngalert/responseactions/...
go test -run 'TestResponseActions|TestRuleResponseActions' ./pkg/services/ngalert/api/ ./pkg/services/ngalert/store/rules/ ./pkg/registry/apps/alerting/rules/...

# Store and API integration tests (SQLite; set the DB matrix env for MySQL/Postgres)
go test -run 'TestIntegrationResponseAction' ./pkg/services/ngalert/responseactions/store/ ./pkg/tests/api/alerting/

# RBAC role snapshots
go test ./pkg/services/ngalert/accesscontrol/

# Frontend
pnpm exec jest --no-watch public/app/features/alerting/unified/components/response-actions
pnpm exec jest --no-watch public/app/features/alerting/unified/triage/instance-details

# E2E
pnpm e2e:playwright e2e-playwright/alerting-suite/response-actions.spec.ts
```

Expected: everything passes. The following suites map directly to success criteria:

| Suite | Success criterion |
|---|---|
| HA dedupe race test (1000 episodes × 3 concurrent writers → exactly 1000 runs) | SC-002 |
| Approval quorum and requester tests | SC-004 |
| Planted-secret suite (secret never found in API, export, run, logs or curl) | SC-005 |
| Link forgery and expiry suite | SC-006 |
| Run visibility test across folders | SC-010 |

## Manual scenarios

### 1. HTTP action, Test, automatic run (US1)

1. Go to **Alerting → Response actions → New action**. Create an HTTP action:
   - `POST http://<echo-host>:<port>/job`
   - header `Authorization: Bearer s3cr3t`, marked **secure**
   - body `{"host":"{{ .Labels.host }}"}`
   - allowed destination `<echo-host>:<port>`

   Save it, then reload. Expected: the header shows as a secure, set value, and `GET /api/v1/alerting/response-actions/<uid>` shows `"secure": true` with no value.
2. Press **Test** with a sample instance `host=ingest-07`. Expected: the echo server receives one request with `"host":"ingest-07"`, and the UI shows the status, headers and body. The run list shows the run with trigger `test`.
3. Create a Grafana-managed rule that always fires (for example a TestData constant above the threshold) with label `host=ingest-07`. In the **Response actions** step, attach the action in **Automatic** mode.
4. Wait for the rule to fire. Expected: exactly one request at the echo server. The instance timeline and the rule's **Runs** tab show a *Succeeded* run.
5. Let the rule keep evaluating for several intervals. Expected: no new runs. Make it resolve and fire again. Expected: one new run.
6. Point the action at a path that returns `500`. Expected: the automatic run shows *Failed* with `attempts: 3`.

### 2. Destination and injection safety (Edge Cases)

1. Change the URL to `http://{{ .Labels.host }}/job` while `allowedDestinations` is unchanged. Expected: saving requires re-entering the secure header (FR-006).
2. Fire the rule with `host=evil.example`. Expected: the run fails with reason `destination_not_allowed` and the echo server receives nothing.
3. Point the action at `http://169.254.169.254/`, adding it to the allowed destinations. Expected: the run fails with reason `blocked_network`.

### 3. Response buttons from chat without login (US2)

1. Point the rule's contact point at a webhook (echo server) or Slack. When it fires, check that the payload's `alerts[0].responseLinks` contains `acknowledge`, `silence_1h`, `silence_4h` and `silence_24h`.
2. Open the `silence_4h` link in a private browser window with no session. Expected: a confirmation page showing the matchers and 4h, and nothing created yet (check **Alerting → Silences**).
3. Press **Confirm** with the name "Jonas". Expected: one silence for the instance labels that ends in 4h, created by *Alerting actions*, with a comment that marks "Jonas" as unverified. Confirm again. Expected: "already silenced", and no second silence.
4. Change one character in the token's payload segment and confirm. Expected: refused, and nothing created.
5. As org admin, turn response buttons off in the settings. Expected: the earlier link is refused with the "turned off" message, and new notifications have no `responseLinks`.
6. In the notification template editor, preview `{{ range .Alerts }}{{ responseLink "silence" "scope=labels" (printf "matchers=region=%s" .Labels.region) "duration=8h" }}{{ end }}`. Expected: a rendered link appears. Opening it returns "expired" (preview links are never usable).

### 4. Manual run with approval (US3)

Create users A (Editor), B (Admin) and C (Admin).

1. Mark the action **Requires approval** with quorum 2, and attach it to the rule in **Manual** mode.
2. As A, open the firing instance, choose **Run action**, then confirm. Expected: the run is *Pending approval*.
3. As A, approve. Expected: refused, because A is the requester. As B, approve. Expected: still pending at 1 of 2. As B, approve again. Expected: "Already approved by you". As C, approve. Expected: the run executes once, and C sees the response.
4. Start another run, then edit the action. Expected: the pending run becomes *Expired* with "action changed".
5. As a Viewer, open the instance. Expected: the actions and runs are visible, and **Run action** is absent or disabled.

### 5. Run detail and Copy as curl (US4)

Open a failed run. Expected: the method, final URL, headers (with `Authorization: [REDACTED]`), body, response status, headers and the first 4 KiB of the body are all shown. Press **Copy as curl** and paste it into a shell after replacing the placeholder. Expected: the same request reaches the echo server.

### 6. Grafana action (US5)

Create a *Add annotation* Grafana action, attach it in Automatic mode, and let the rule fire. Expected: the annotation exists and was created by the *Alerting actions* service account. As an Editor, try to create a *Grafana API request* action. Expected: `403`.

### 7. Rules as code (US6)

Export the rule (**More → Export**, YAML and HCL). Expected: a `responseActions` block with the inputs and no secrets. Re-import it through file provisioning with a changed input. Expected: the UI shows the new value. Try to delete the action. Expected: `409`, listing the rule.

### 8. Toggle off

Set `alertingResponseActions = false` and restart. Expected:

- The action endpoints return `404`.
- No buttons appear in notifications.
- Firing rules start no runs.
- The rule export still round-trips its `responseActions`.
