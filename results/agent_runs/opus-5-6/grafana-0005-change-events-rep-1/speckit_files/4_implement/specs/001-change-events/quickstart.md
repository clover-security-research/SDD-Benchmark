# Quickstart: Validating Change Events

Runnable checks that the feature works end to end. Formats are defined in [contracts/](./contracts/) and tables in [data-model.md](./data-model.md).

## Setup

```ini
# conf/custom.ini
[feature_toggles]
changeEvents = true
```

```bash
make run      # backend, localhost:3000, admin/admin
pnpm start    # frontend, in a second terminal
```

```bash
export GF=http://admin:admin@localhost:3000

curl -s "$GF/api/change-sources" -H 'Content-Type: application/json' \
  -d '{"name":"payments","type":"github","defaultLabels":{"env":"prod"}}' | tee /tmp/source.json

export SRC=$(jq -r .source.uid /tmp/source.json)
export SECRET=$(jq -r .generated.signingSecret /tmp/source.json)

send() { # send '<json body>'
  local t; t=$(date +%s)
  local sig; sig=$(printf '%s.%s' "$t" "$1" | openssl dgst -sha256 -hmac "$SECRET" | sed 's/^.* //')
  curl -s -w ' %{http_code}\n' "http://localhost:3000/api/change-events/ingest/$SRC" \
    -H 'Content-Type: application/json' -H "X-Grafana-Signature: t=$t,v1=$sig" --data-binary "$1"
}
```

## 1. Receive and read an event (US1)

```bash
send '{"kind":"deploy.finished","message":"v2.14.3","labels":{"service":"payments-api"}}'
curl -s "$GF/api/change-events/events?service=payments-api" | jq '.events[0] | {message, labels}'
curl -s "$GF/api/annotations?tags=change" | jq '.[0] | {text, tags, data}'
```

**Expect**: `202` with `"status":"accepted"`. Within seconds the event has labels `service=payments-api` and `env=prod`. The annotation has the `change` tag and an empty `data`.

In the browser, create a dashboard with a `service` variable that includes `payments-api`. The Changes annotation is on and shows the marker. Choosing another service hides it.

## 2. Refuse bad deliveries (US1, SC-004)

```bash
SECRET=wrong send '{"kind":"custom"}'
curl -s -w ' %{http_code}\n' "http://localhost:3000/api/change-events/ingest/$SRC" \
  -H 'Content-Type: application/json' -d '{"app":{"metadata":{"name":"x"}}}'
```

**Expect**: `401` with the same body for both, and no new event.

## 3. Turn off, delete and restore (US2)

```bash
curl -s -X DELETE "$GF/api/change-sources/$SRC"
send '{"kind":"custom","message":"while deleted"}'
curl -s -X POST "$GF/api/change-sources/$SRC/restore" -H 'Content-Type: application/json' -d '{}'
send '{"kind":"custom","message":"after restore"}'
```

**Expect**: `410`, then a restore response with the refused period, then `202`. "while deleted" never appears; earlier events are still there.

## 4. Quiet during a deploy (US4)

Turn on **Quiet during deploys** for the source. Create two firing alert rules, labelled `service=payments-api, env=prod` and `service=other, env=prod`.

```bash
send '{"kind":"deploy.started","deploymentId":"d1","labels":{"service":"payments-api"}}'
curl -s "$GF/api/alertmanager/grafana/api/v2/silences" | jq '.[] | {comment, status, matchers}'
send '{"kind":"deploy.finished","deploymentId":"d1","labels":{"service":"payments-api"}}'
```

**Expect**: one active silence matching both labels exactly, with a comment naming the source and deployment. Only the first alert is silenced. The silence expires within 30 seconds of the finish event.

Then check that:

- a start with no `service` records an event, creates no silence and shows the reason;
- after you expire the silence by hand, another start for the same deployment does not recreate it.

## 5. Permissions (US3, US7, SC-005)

As a Viewer, open an event in the drawer, then request its raw delivery.

**Expect**: the event is visible, with no raw delivery or resend option. `GET …/events/{uid}/delivery` returns `404`. As Admin it returns the body, and the copied curl command contains a placeholder instead of the secret.

Remove the Viewer's `annotations:read` permission for organization annotations and repeat. **Expect**: `403`. Changing the permissions of a basic role needs Grafana Enterprise. On OSS, the integration tests in `pkg/tests/api/changeevents/` cover this.

## 6. Several orgs (US6)

As admin of orgs A and B, but a Viewer in C, add B and then C to a source in A.

**Expect**: B is saved and receives events. C is refused with `403` and nothing is saved. After an admin of B removes the source from B, B receives nothing more, and saving the source in A does not add B back.

## 7. Argo CD credential stays private (US5, FR-012)

With `[server] router_logging = true` and tracing on, turn on Argo CD deliveries, send a delivery to the Argo CD URL, and search the logs and trace for the credential.

**Expect**: the path ends in `REDACTED`. Repeat with `serve_from_sub_path = true`.

## 8. Provisioning (US8)

Put the example from [contracts/configuration.md](./contracts/configuration.md#provisioning-file) in `conf/provisioning/change-sources/` with its variables set, then restart, or call `POST /api/admin/provisioning/change-sources/reload` as server admin. Leave out orgs and dashboards that do not exist on the instance.

**Expect**: the source is marked as provisioned and is read-only, except for turning it off. It stays off after a reload. An invalid `type` gives an error naming the file and field.

## Automated checks

```bash
go test ./pkg/services/changeevents/... ./pkg/services/provisioning/changesources/... ./pkg/middleware/...
go test -run TestIntegration ./pkg/services/changeevents/... ./pkg/services/annotations/... ./pkg/tests/api/changeevents/...
make devenv sources=postgres_tests,mysql_tests && make test-go-integration-postgres && make test-go-integration-mysql
pnpm exec jest --no-watch public/app/features/change-events
pnpm typecheck && pnpm lint && make lint-go
```

## Load (SC-002)

Start Grafana with PostgreSQL and `max_open_conn = 100` in the `[database]` section, because the number of connections has no limit by default. For higher rates, also set `max_idle_conn = 100`. The default of 2 opens a new connection for most queries, which can use up the ports of the machine. Then run:

```bash
go run ./devenv/change-events-load -url http://localhost:3000 -rate 50 -duration 10m
```

The script sends 50 signed deliveries per second. It uses six sources, because one source accepts 600 deliveries per minute by default. Every source has one receiving org. The script exits with an error unless 99% of the deliveries are acknowledged in under 150 ms and every sampled event is visible within 5 seconds. Use a test instance: the events stay in the database.

Result on 2026-12-25, PostgreSQL, one Grafana instance, on a shared machine with 192 cores and a load average of 170 to 270:

| Measure | Target | Result |
|---|---|---|
| Accepted | all | 30,000 of 30,000 |
| Acknowledged in under 150 ms | 99% | 99.99% (p50 6.6 ms, p99 39.3 ms, max 191.5 ms) |
| Visible after acknowledgement (1,200 sampled) | under 5 s | p50 15.5 ms, p99 159.3 ms, max 1.09 s |

An earlier run without a connection limit missed both targets while frontend builds ran on the same machine: publishing fell behind by about a minute, and database connections were reset. After it, workers were changed to claim tasks in batches, because a busy pool claimed them one at a time.

At four times the rate (200 per second for 30 seconds) with `max_idle_conn = 100`, every sampled event was visible within 0.4 s, and 97% of the deliveries were acknowledged in under 150 ms. With the default of 2 idle connections, the same rate ran out of ports and publishing fell behind.
