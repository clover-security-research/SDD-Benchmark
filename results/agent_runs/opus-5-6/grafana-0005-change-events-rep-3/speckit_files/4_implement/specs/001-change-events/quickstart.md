# Quickstart: Validating Change Events

How to run the feature locally and prove that it works. Request and response details are in [contracts/](contracts/), tables in [data-model.md](data-model.md).

## Prerequisites

- Go and Node versions from `go.mod` and `.nvmrc`, GCC, `openssl`, `curl`, `jq`.
- `conf/custom.ini`:

  ```ini
  [feature_toggles]
  changeEvents = true
  ```

- Start Grafana in two terminals:

  ```bash
  make run      # http://localhost:3000, admin/admin
  pnpm install --frozen-lockfile && pnpm start
  ```

## Automated checks

```bash
# Backend
go test ./pkg/services/changeevents/... ./pkg/services/annotations/... ./pkg/services/publicdashboards/...
go test ./pkg/services/provisioning/changesources/... ./pkg/middleware/...
go test -run TestOSSMigrationIDsGolden ./pkg/services/sqlstore/migrations/
go test -run TestIntegration ./pkg/tests/api/changeevents/...

# Migrations and queries on all databases
make devenv sources=postgres_tests,mysql_tests
make test-go-integration-postgres
make test-go-integration-mysql

# Frontend
pnpm exec jest --no-watch public/app/features/change-events public/app/plugins/datasource/grafana
pnpm typecheck && pnpm lint
pnpm e2e:playwright e2e-playwright/various-suite/change-events.spec.ts
```

## Setup for the scenarios

```bash
G=http://localhost:3000; A='admin:admin'
R=$(curl -s -u $A -H 'Content-Type: application/json' $G/api/change-sources -d '{
  "uid":"payments-ci","name":"payments-ci","type":"generic","enabled":true,
  "defaultLabels":{"env":"prod","team":"payments"}}')
export CHANGE_SOURCE_SECRET=$(echo "$R" | jq -r .newCredentials.signingSecret)

send() {  # send <json body>
  local t=$(date +%s)
  local sig=$(printf '%s.%s' "$t" "$1" | openssl dgst -sha256 -hmac "$CHANGE_SOURCE_SECRET" | sed 's/^.* //')
  printf '%s' "$1" | curl -s -w ' %{http_code}\n' -X POST $G/api/change-events/ingest/payments-ci \
    -H 'Content-Type: application/json' -H "X-Grafana-Signature: t=$t,v1=$sig" --data-binary @-
}
START='{"kind":"deploy.started","message":"payments-api v2.14.3","labels":{"service":"payments-api"},"deployment":{"id":"1"}}'
FINISH='{"kind":"deploy.finished","message":"payments-api v2.14.3","labels":{"service":"payments-api"},"deployment":{"id":"1"}}'
```

## Scenarios

### 1. Receive changes (Story 1)

| Step | Expected |
| --- | --- |
| `send "$START"` | `202`, `accepted`, an event UID |
| `curl -s -u $A "$G/api/change-events?service=payments-api"` within 5 seconds | One event with labels `env`, `team` and `service` |
| `send "$START"` again | `202`, `duplicate`, the same UID, still one event |
| `CHANGE_SOURCE_SECRET=wrong send "$START"` | `401`, still one event |
| Select **Send test event** in the UI | An event marked as a test, no silence |

### 2. See changes (Story 2)

1. Create a dashboard with a `service` variable. The **Changes** annotation is on.
2. Select `payments-api`. The marker appears. Select another service. It disappears.
3. Open the drawer as a Viewer and filter by text.
4. Share the dashboard publicly with annotations enabled and add a tag query for `change`. In a private browser window, no change events appear, and `/api/public/dashboards/<token>/annotations` returns none.
5. Create a snapshot. Its JSON contains no change events.

### 3. Enrichment (Story 3)

| Step | Expected |
| --- | --- |
| Send an event with `repository` set to a public GitHub repository and one of its commits | Title, author and diff size within 30 seconds |
| Send one with `repository` `http://127.0.0.1:9999/a/b`, with `nc -l 9999` running | Nothing arrives at `nc`; the event says the provider is not configured |
| Add `http://127.0.0.1:9999` as a provider and repeat | Still nothing arrives; reason `address_not_allowed` |

### 4. Stop and restore (Story 4)

| Step | Expected |
| --- | --- |
| Delete the source, then `send` a new event | `410`, no new event, open silences end |
| Restore it, then `send` again | `202`; earlier events are intact; the refused period is shown |
| Rotate with `revokePrevious: true` and send with the old secret | `401` |
| Rotate normally and send with the old secret | `202` |

### 5. Quiet during deploys (Story 5)

Turn the setting on. Use new deployment IDs, because deployment `1` has already been used.

| Step | Expected |
| --- | --- |
| Send a start | **Alerting > Silences** shows one silence with matchers `service`, `env` and `team`, and a link to the event |
| Send the matching finish | The silence ends within 10 seconds |
| Send a start without `service` | No silence; the event says why |
| Send a start, expire the silence by hand, send another start with a different message | No new silence |
| Send a finish, then a start for the same deployment | No silence |

### 6. Several tools (Story 6)

| Step | Expected |
| --- | --- |
| Post the [Argo CD body](contracts/ingest.md#argo-cd-body) to the ordinary URL | `401` |
| Turn on Argo CD deliveries and post it to the private URL | `202`, with the source's labels |
| `grep` the credential in `data/log/grafana.log` with `[server] router_logging = true` | No match |

### 7. Several orgs (Story 7)

Create orgs B and C, and a user who is Admin in the main org and B but Viewer in C.

| Step | Expected |
| --- | --- |
| As that user, `PUT` with `targetOrgIds: [B]` | `200`; new events appear in B |
| `PUT` with `[B, C]` | `403`; nothing changed |
| As an admin of B, stop the source under **From other organizations** | New events no longer appear in B, and still appear in the main org |

### 8. Troubleshoot (Story 8)

1. As an admin, open an event, copy the curl command and run it with `CHANGE_SOURCE_SECRET` set. It returns `duplicate`.
2. As a Viewer, request `/api/change-sources/payments-ci/deliveries/<eventUid>`. It returns `403`.
3. Repeat step 1 for an event whose message is `'; touch /tmp/pwned; $(touch /tmp/pwned) '`. No file is created.

### 9. Provisioning (Story 9)

Add a file from the [provisioning contract](contracts/configuration.md#provisioning) and restart. The source accepts deliveries and is read-only. With an 8-character secret, the log names the file and source, and the source is inactive.

### 10. Toggle off

Set the toggle to `false`. Ingest and all feature routes return `404`, the UI entries are gone, and an open silence ends at its set time.

## Load check (SC-002)

Send 50 signed deliveries per second for 5 minutes to one instance on PostgreSQL, spread over 10 sources so that none reaches its limit of 600 per minute.

- 99th percentile of the `202` response under 150 ms.
- `grafana_change_events_processing_delay_seconds` 99th percentile under 5 seconds.
