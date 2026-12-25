# Quickstart: Validating Change Events

Proves the feature end to end. Details are in the [contracts](./contracts/) and [data model](./data-model.md).

## Setup

```bash
# conf/custom.ini
#   [feature_toggles]
#   changeEvents = true
make run        # http://localhost:3000, admin/admin
pnpm start      # in a second terminal
```

Create a source and keep the values that are shown once:

```bash
curl -s -u admin:admin -H 'Content-Type: application/json' \
  http://localhost:3000/api/change-sources \
  -d '{"name":"payments-ci","type":"generic","defaultLabels":{"env":"prod"},"quiet":{"enabled":true,"windowSeconds":900}}'
export SRC=<uid> SECRET=<newCredentials.signingSecret>
```

Helper that signs and sends a Generic delivery:

```bash
send() {
  local t=$(date +%s)
  local sig=$(printf '%s.%s' "$t" "$1" | openssl dgst -sha256 -hmac "$SECRET" -r | cut -d' ' -f1)
  curl -s -w '\n%{http_code}\n' -H 'Content-Type: application/json' \
    -H "X-Grafana-Signature: t=$t,v1=$sig" --data-binary "$1" \
    "http://localhost:3000/api/change-events/ingest/$SRC"
}
START='{"kind":"deploy.started","message":"payments-api v2.14.3","deploymentId":"d1","labels":{"service":"payments-api"}}'
FINISH='{"kind":"deploy.finished","message":"payments-api v2.14.3","deploymentId":"d1","labels":{"service":"payments-api"}}'
```

## Scenarios

| # | Do | Expect | Covers |
|---|---|---|---|
| 1 | `send "$START"` | `202` with an event ID. Within 5 s it is in `/api/annotations?tags=change` with `env:prod` and `service:payments-api` | Story 1, SC-002 |
| 2 | Same with `SECRET=wrong` | `401`, no new annotation | SC-004 |
| 3 | Repeat scenario 1's exact request, including its signature | `202` `duplicate`, no second event | FR-020 |
| 4 | Open **Alerting > Silences** after scenario 1, then `send "$FINISH"` | One 15-minute silence matching `env=prod` and `service=payments-api`; it ends within 10 s of the finish | Story 4, SC-005 |
| 5 | Send a start without `service` | Event recorded, no silence, reason on the source's deliveries | FR-042 |
| 6 | End a silence by hand, then send the start again | Silence is not recreated | Story 4.6 |
| 7 | Disable the source while its silence is open, then `send "$START"` | Silence ends; `410` | Story 5 |
| 8 | Delete, wait, restore | Settings back, gap shown, same secret works | Story 5 |
| 9 | Rotate, send with the old secret, then rotate with `revokePrevious` | `202`, then `401` at once | FR-007 |
| 10 | Send a body with a top-level `app` object | `403` until Argo CD is enabled, then `401` without the right `key` | Story 6 |
| 11 | As a Viewer, open a dashboard with a `service` variable | Markers and drawer follow the variable; no raw delivery offered | Story 2 |
| 12 | As a Viewer, call `/api/change-sources` and the delivery route | `403` | SC-006 |
| 13 | Message `<a href="https://evil.example">x</a>` | Appears literally in tooltip, drawer and annotations list panel | FR-032 |
| 14 | Commit on a host that is not approved | Event recorded, no outbound request, `connection_not_approved` for source managers | Story 3.3 |
| 15 | Share a dashboard with a `change` tags annotation publicly | No change events on the public page | FR-029 |
| 16 | Create orgs B and C, manage sources in B, be a Viewer in C; add each as target | B saved, C `403` with nothing saved | Story 7 |
| 17 | Run the copied curl command for a body containing `'; touch /tmp/pwned; '` | New event, no file created | Story 8.3 |
| 18 | Send an Argo CD delivery with tracing on and `[log] level = debug`, then search logs and spans for the key | No match | FR-006 |
| 19 | Turn the toggle off and restart | Every route `404` | Story 9.3 |

## Automated tests

```bash
go test ./pkg/services/changeevents/... ./pkg/services/provisioning/changesources/... ./pkg/middleware/...
go test ./pkg/services/publicdashboards/... ./pkg/services/secrets/migrator/...
go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden
go test -run TestIntegration ./pkg/services/changeevents/... ./pkg/tests/api/changeevents/...

make devenv sources=postgres_tests,mysql_tests
make test-go-integration-postgres

pnpm exec jest --no-watch public/app/features/change-events public/app/plugins/datasource/grafana
pnpm typecheck && pnpm lint && make lint-go
pnpm e2e:playwright e2e-playwright/various-suite/change-events.spec.ts
```

## Load check (SC-002, SC-003)

Send 50 signed deliveries per second for 10 minutes, spread over at least 5 sources because one source is limited to 10 per second. Use PostgreSQL or MySQL. Pass if 99% of responses take under 150 ms and 95% of `grafana_change_events_processing_lag_seconds` is under 5 s.
