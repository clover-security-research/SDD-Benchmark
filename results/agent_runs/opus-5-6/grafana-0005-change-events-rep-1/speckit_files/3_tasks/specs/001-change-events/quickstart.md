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

**Expect**: `202` with `"status":"accepted"`. Within seconds the event has labels `service=payments-api` and `env=prod`. The annotation has the `change` tag and no `data`.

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

Remove the Viewer's `annotations:read` permission for organization annotations and repeat. **Expect**: `403`.

## 6. Several orgs (US6)

As admin of orgs A and B, but a Viewer in C, add B and then C to a source in A.

**Expect**: B is saved and receives events. C is refused with `403` and nothing is saved. After an admin of B removes the source from B, B receives nothing more, and saving the source in A does not add B back.

## 7. Argo CD credential stays private (US5, FR-012)

With `[server] router_logging = true` and tracing on, turn on Argo CD deliveries, send a delivery to the Argo CD URL, and search the logs and trace for the credential.

**Expect**: the path ends in `REDACTED`. Repeat with `serve_from_sub_path = true`.

## 8. Provisioning (US8)

Put the example from [contracts/configuration.md](./contracts/configuration.md#provisioning-file) in `conf/provisioning/change-sources/` with its variables set, then restart.

**Expect**: the source is marked as provisioned and is read-only, except for turning it off. It stays off after a reload. An invalid `type` gives an error naming the file and field.

## Automated checks

```bash
go test ./pkg/services/changeevents/... ./pkg/services/provisioning/changesources/... ./pkg/middleware/...
go test -run TestIntegration ./pkg/services/changeevents/... ./pkg/services/annotations/... ./pkg/tests/api/changeevents/...
make devenv sources=postgres_tests,mysql_tests && make test-go-integration-postgres && make test-go-integration-mysql
pnpm exec jest --no-watch public/app/features/change-events
pnpm typecheck && pnpm lint && make lint-go
```

**Load (SC-002)**: on PostgreSQL, send 50 signed deliveries per second for 10 minutes to a source with one receiving org. Expect 99% acknowledged in under 150 ms and visible within 5 seconds.
