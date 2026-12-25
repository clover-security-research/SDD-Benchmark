# Quickstart: Validating Change Events

Prerequisites: Go and Node per `.nvmrc`/`go.mod`; no external DB (SQLite).

## 1. Run the backend tests

```bash
go test ./pkg/services/changeevents/...
go test -run 'TestIntegrationChangeEvents' ./pkg/services/changeevents/... ./pkg/api/
```

Expected: format/auth/label/enrichment/window tests pass; integration tests cover US1–US9 acceptance scenarios (see `contracts/`).

## 2. Run Grafana with the toggle

```bash
GF_FEATURE_TOGGLES_ENABLE=changeEvents make run
```

Log in as `admin`/`admin`.

## 3. Create a source and send events

1. Open **Administration → Change events** (`/org/change-events`), create a Generic source named `payments`, default labels `service=payments-api,env=prod`; copy the ingest URL and the secret (shown once).
2. Press **Send test event**: it appears in the list/drawer.
3. Send a signed Generic delivery (see `contracts/ingest.md` for the signature recipe):

```bash
BODY='{"kind":"deploy.started","deployment_id":"d-1","message":"payments-api v2.14.3"}'
TS=$(date +%s)
SIG=$(printf '%s.%s' "$TS" "$BODY" | openssl dgst -sha256 -hmac "$SECRET" -hex | sed 's/^.* //')
curl -i -X POST "$INGEST_URL" -H "X-Grafana-Timestamp: $TS" -H "X-Grafana-Signature: $SIG" -d "$BODY"
```

Expected: `202` with `event_id`. A wrong signature returns `401` and nothing is stored.

## 4. Read changes

- `GET /api/change-events/timeline?service=payments-api&from=now-6h` returns the event (no raw body/URL as a Viewer).
- Dashboard with a `service` variable: add the **Changes** annotation; marker shows on hover context.
- Explore → Annotations query with tag `change`.

## 5. Quiet during deploys

Enable it on the source, send `deploy.started` twice then `deploy.finished` with the same `deployment_id`; check **Alerting → Silences**: one silence, extended, then expired.

## 6. Lifecycle

Rotate the secret (old valid 24 h), disable (delivery → `410`, silences ended), delete, restore from **Recently deleted**.

## 7. Frontend tests

```bash
pnpm exec jest --no-watch public/app/features/change-events
pnpm typecheck
```
