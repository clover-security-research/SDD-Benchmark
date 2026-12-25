# Quickstart: validating Alert Response Actions

Shows that the feature works end to end. Endpoints and fields are described in [contracts/http-api.md](./contracts/http-api.md), tables in [data-model.md](./data-model.md).

## Prerequisites

- Go and Node versions from `go.mod` and `.nvmrc`, GCC, and Docker for database and HA tests.
- `conf/custom.ini`:

  ```ini
  [feature_toggles]
  alertingResponseActions = true

  [unified_alerting.response_actions]
  # Test only: the default list blocks loopback, where the test receiver runs.
  blocked_destinations = 169.254.0.0/16
  ```

- An HTTP receiver on `localhost:9999` that prints requests and echoes them back.

```bash
make run                             # backend, admin/admin
pnpm install --frozen-lockfile && pnpm start
```

## Automated checks

```bash
# Unit
go test ./pkg/services/ngalert/responseactions/...
go test -race -run 'Episode|Claim|Approval|Link' ./pkg/services/ngalert/...

# Concurrency on all databases (SC-001, SC-005)
make devenv sources=postgres_tests,mysql_tests
make test-go-integration-postgres
make test-go-integration-mysql

# Frontend
pnpm exec jest --no-watch public/app/features/alerting/unified
pnpm typecheck && pnpm lint

# End to end
pnpm e2e:playwright e2e-playwright/alerting-suite
```

After generating code (`make gen-go`, `make gen-feature-toggles`, `make gen-apps`, `make swagger-gen`, `make i18n-extract`), `git status` must show no further changes on a second run.

## Scenarios

### 1. Automatic HTTP action (Story 1)

1. Create an HTTP action: `POST http://localhost:9999/restart`, secure header `Authorization: Bearer s3cret`, body `{"host": "{{ .Labels.host }}"}`.
2. Select **Test** with sample data. *Expected*: status, headers and body are shown, and the echoed token is redacted.
3. Attach it in Automatic mode to a rule that fires for one host, evaluated every 10 seconds.
4. Let it fire for 2 minutes, resolve, and fire again. *Expected*: two requests with different `X-Grafana-Run-Id` values.
5. Change the action's host without entering the token. *Expected*: refused.
6. Give the instance the label `host = a","admin":"true`. *Expected*: the body has one `host` field containing that text.

### 2. Three replicas

Start three replicas with a shared MySQL database and HA clustering, as in `devenv/docker/ha_test`. Fire 1,000 instances. *Expected*: exactly 1,000 requests. Kill the replica that is executing a slow run: within 5 minutes the run is *Failed*, "interrupted, outcome unknown", and is not sent again.

### 3. Run history (Story 2)

As a Viewer with access to the folder, open a failed run. *Expected*: request, response and error are visible and the token is not. **Copy as curl** contains `$AUTHORIZATION`. As a Viewer without access, open the same address: *not found*. Return `<script>alert(1)</script>` from the receiver: it is shown as text.

### 4. Response links (Story 3)

Before the library change is released, get a link from the link service test helper. Afterwards, take it from a Slack or webhook notification.

1. Open **Silence 4h** in a private window. *Expected*: details are shown and no silence exists yet.
2. Confirm. *Expected*: a 4-hour silence for that instance, marked as made through a response link.
3. Confirm again. *Expected*: the same silence, no second one.
4. Change any character of the token, or add `?duration=99h`. *Expected*: refused.
5. Turn links off in the org's alerting settings and confirm another link. *Expected*: refused.
6. Search the Grafana log at debug level for the token. *Expected*: not found.

### 5. Manual run (Story 4)

As an Editor, use **Run action** on an instance and confirm. *Expected*: one run, with you as requester. As a Viewer, `POST /api/v1/response-action-runs` returns `403`. Sending the same `confirmationId` twice returns the same run.

### 6. Approval (Story 5)

Set a quorum of 2. Request a run as an Admin and approve it yourself. *Expected*: not counted, with an explanation. Edit the action's body, then approve as two other approvers. *Expected*: one request, with the **original** body. As an Editor, try to remove the approval requirement: `403`.

### 7. Grafana actions (Story 6)

Attach *Pause rule* and fire the rule. *Expected*: only that rule is paused. Delete the user who created the action and repeat: it still works. As an Editor, create a *Grafana API request* action: `403`. As an Admin, create one for `POST /api/serviceaccounts`: the run fails with a permission error.

### 8. Governance and provisioning (Story 8)

1. With the default `blocked_destinations`, run an action against `http://127.0.0.1:9999`, a DNS name resolving to it, and a public address redirecting to it. *Expected*: `destination_blocked` and nothing received.
2. Set `max_runs_per_minute = 1` and fire two instances. *Expected*: one executes, one fails with `run_cap_exceeded`, and the notification arrives.
3. Provision an action and a rule from files, restart, then update the rule through the ruler API without `response_actions`. *Expected*: attachments are kept.
4. Delete an attached action. *Expected*: refused, with the number of rules.

### 9. No effect on alerting (SC-008)

With 500 rules evaluated every 10 seconds, compare evaluation and notification durations with the feature off, and with every rule having an automatic action whose destination never answers. *Expected*: within 5%.

### 10. Turned off

Turn the toggle off with runs pending. *Expected*: nothing executes, links are refused, and definitions and attachments are back when it is turned on again.
