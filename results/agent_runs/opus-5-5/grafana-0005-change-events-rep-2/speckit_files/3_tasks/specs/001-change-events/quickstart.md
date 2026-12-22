# Quickstart: Validating Change Events

**Feature**: `001-change-events` | Contracts: [ingest](./contracts/ingest-api.md),
[management](./contracts/management-api.md), [timeline](./contracts/timeline-api.md),
[provisioning/config/metrics](./contracts/provisioning-config-metrics.md) | Model: [data-model.md](./data-model.md)

This guide proves the feature end to end on a local instance. It does not contain implementation code.

## Prerequisites

- Go (version in `go.mod`), Node (version in `.nvmrc`), pnpm, GCC (SQLite).
- `conf/custom.ini`:

  ```ini
  [feature_toggles]
  changeEvents = true

  [change_events]
  max_deliveries_per_minute = 600
  enrichment_enabled = true
  ```

- `make run` (backend, `http://localhost:3000`, admin/admin) and `pnpm start` (frontend).
- Shell helpers: `jq`, `openssl`, `curl`.

## Automated checks

```bash
# Backend unit tests (format detection/auth/mapping, normalisation, silence builder, SSRF guard, queue)
go test ./pkg/services/changeevents/...
go test ./pkg/services/provisioning/changesources/...
# SQL-matrix integration tests (TestIntegration*): store, queue claiming, dedup, fan-out, purge
go test -run TestIntegration ./pkg/services/changeevents/...
# API tests (ingest status codes, RBAC, cross-org targets, raw-body gating)
go test -run 'TestChangeEvents' ./pkg/services/changeevents/api/...
# Migration golden test — fails until a HUMAN regenerates the golden file (agents must not)
go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden

# Frontend
pnpm exec jest --no-watch public/app/features/change-events
pnpm exec jest --no-watch public/app/plugins/datasource/grafana
pnpm typecheck && pnpm lint

# E2E
pnpm e2e:playwright e2e-playwright/various-suite/change-events.spec.ts
```

Expected: all pass (except the golden test before human regeneration).

## Manual scenarios

Set `G=http://admin:admin@localhost:3000`.

### 1. Create a source and send a signed GitHub delivery (US1)

```bash
RESP=$(curl -s -XPOST $G/api/change-events/sources -H 'Content-Type: application/json' \
  -d '{"name":"payments-ci","type":"github","defaultLabels":{"env":"prod","team":"payments"}}')
URL=$(echo "$RESP" | jq -r .source.ingestUrl); SECRET=$(echo "$RESP" | jq -r .secret)
BODY='{"deployment_status":{"state":"success"},"deployment":{"id":42,"sha":"a1b2c3d","environment":"prod"},"repository":{"name":"payments-api","html_url":"https://github.com/acme/payments-api","default_branch":"main"}}'
SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "$SECRET" -hex | awk '{print $2}')
curl -si -XPOST "$URL" -H 'X-GitHub-Event: deployment_status' -H "X-Hub-Signature-256: sha256=$SIG" \
  -H 'X-GitHub-Delivery: d-1' -d "$BODY"
```

Expected: `202 {"result":"accepted",...}`; within 5 s
`curl -s "$G/api/change-events/timeline?from=0&to=$(date +%s)000&service=payments-api"` lists a
`deploy.finished` event with labels `env=prod, team=payments, service=payments-api`.
`GET $G/api/change-events/sources` does **not** contain the secret.

### 2. Rejections (US1, Edge cases, FR-014)

| Send | Expected |
|---|---|
| Same request with wrong `X-Hub-Signature-256` | 401, nothing written, delivery listed as `invalid_signature` |
| `X-GitHub-Event: star` correctly signed | 202 `ignored` |
| Same `X-GitHub-Delivery: d-1` again | 202 `duplicate`, no second event |
| Generic with timestamp 6 min old | 401 `timestamp_out_of_window` |
| Generic with `kind: "deploy.bogus"` | 400 listing valid kinds |
| 6 MB body | 413 |
| unknown source UID | 404 `not found` |
| > limit deliveries/minute | 429 with `Retry-After` |
| delivery label `change_source: spoof` | label dropped |

Generic signing: `TS=$(date +%s); SIG=$(printf '%s.%s' "$TS" "$BODY" | openssl dgst -sha256 -hmac "$SECRET" -hex | awk '{print $2}')`,
headers `X-Grafana-Change-Timestamp: $TS`, `X-Grafana-Change-Signature: v1=$SIG`.

### 3. Read surfaces and permissions (US2, US3)

- Create a dashboard with a `service` custom variable = `payments-api`: the "Changes" annotation is enabled;
  the marker shows the one-line summary on hover; the Changes drawer lists the event.
- Explore → `-- Grafana --` → Annotations query, tag `change` → event returned.
- Alert rule with label `service=payments-api` → "Changes in the last 6h" lists it.
- As Viewer: drawer works; event detail has **no** View raw delivery / Copy as curl;
  `GET /api/change-events/events/<uid>/raw` → 404; `GET /api/annotations?tags=change` `data` contains no body.
- As Admin: View raw delivery shows the body as text; Copy as curl contains `<REPLACE_WITH_SIGNATURE>` and
  no secret. Filling in a fresh signature and running it with a new `X-GitHub-Delivery` recreates the event.
- Send a Generic delivery whose `message` is `<img src=x onerror=alert(1)>` and a link `javascript:alert(1)`:
  message rendered literally, link dropped.

### 4. Quiet during deploys (US4)

Enable `quietDuringDeploys {enabled:true, windowMinutes:15}` on the source, send Generic
`deploy.started` with `deploymentId: X`, labels `service=payments-api, env=prod`.

- Alerting → Silences shows one silence: matchers `service=payments-api`, `env=prod`, `team=payments`,
  ends in 15 min, comment "Created by change source *payments-ci* for deployment *X*".
- Send `deploy.started` X again → same silence, later end. Send `deploy.finished` X → silence expired.
- `deploy.started` without `service` label → no silence; event detail shows the reason.
- `deploy.started` without `deploymentId` → silence created, ends on its own.
- With `allowUnverifiedArgoCD` on, Argo CD delivery without secret → event marked unverified, no silence.

### 5. Multi-format and multi-org (US5, US7)

- Send a GitLab `Deployment Hook` (`X-Gitlab-Token: $SECRET`) and an Argo CD body with
  `X-Grafana-Change-Secret: $SECRET` to the same URL → both accepted with correct `format`.
- Argo CD body without the secret (opt-in off) → 401. Body with `app` object plus `X-GitHub-Event` but no
  GitHub signature → 401.
- Create orgs B and C; make admin a writer in B only. `PUT` source with `alsoPostTo:[B,C]` → 403 naming C.
  With `[B]` → event appears in A and B. In B: `GET /api/change-events/incoming` lists the source;
  `DELETE /incoming/<uid>` → next delivery reaches only A.

### 6. Enrichment and SSRF (US6)

- Event with a commit on public `https://github.com/grafana/grafana` → detail shows title/author/PR.
- Commit `repoUrl` on `http://127.0.0.1:8080/x/y` or `http://169.254.169.254/...` (not listed) →
  no outbound request (check `grafana_change_events_enrichment_requests_total{status="blocked"}`), detail says
  "host not allowed for enrichment".
- Same SHA in 10 events → one outbound request (metric increments once).
- 50 commits → 20 enriched, detail notes skipped.
- `enrichment_enabled=false` → no outbound requests.

### 7. Lifecycle (US8, US9)

- Disable → valid delivery returns 410. Enable → 202.
- Delete → 410; `POST /sources/<uid>/restore` → same `ingestUrl`, old secret still works, past events intact.
- `rotate-secret` → old and new secrets both accepted; with `revokePrevious:true` old one → 401.
- Provision `conf/provisioning/change_sources/demo.yaml` for org 1 and restart → source shows "provisioned";
  `PUT` returns 403.
- Set `max_sources_per_org = 1`, create a second → 422 stating the limit.
- Editor without the writer role → `POST /sources` 403; with `fixed:changesources:writer` → 201.

### 8. Observability

`curl -s localhost:3000/metrics | grep grafana_change_events_` shows the four metric families with only
bounded labels. Server log has one line per delivery and no secrets/bodies
(`grep -E 'gce_|sha256=' data/log/grafana.log` → no matches).

### 9. Toggle off

Set `changeEvents = false`, restart: ingest URL → 404, admin page/drawer hidden, existing events still
visible via `GET /api/annotations?tags=change`.
