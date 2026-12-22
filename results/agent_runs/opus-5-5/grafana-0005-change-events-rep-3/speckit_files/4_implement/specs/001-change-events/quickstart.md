# Quickstart: Validate Change Events

**Feature**: `001-change-events` | **Spec**: [spec.md](./spec.md) | **Contracts**: [contracts/](./contracts/)

Runnable scenarios that prove the feature works end to end. Request and response formats are in
[contracts/ingest-api.md](./contracts/ingest-api.md) and [contracts/change-sources-api.md](./contracts/change-sources-api.md);
tables in [data-model.md](./data-model.md).

## Prerequisites

- Go (version from `go.mod`), Node (version from `.nvmrc`), `pnpm install --frozen-lockfile`.
- `conf/custom.ini`:

  ```ini
  [feature_toggles]
  changeEvents = true

  [change_events]
  enrichment_allow_internal_hosts = true   # only for the local fake-provider scenario
  ```

- Start: `make run` (backend, `localhost:3000`, admin/admin) and `pnpm start` (frontend).
- Helper for signed Generic deliveries (shell):

  ```bash
  sign() { # $1=secret $2=body-file
    t=$(date +%s); s=$(printf '%s.' "$t" | cat - "$2" | openssl dgst -sha256 -hmac "$1" -hex | awk '{print $2}')
    echo "t=$t,v1=$s"
  }
  ```

## Automated checks

```bash
go test ./pkg/services/changeevents/...                       # unit tests (formats, auth, mapping, windows, enrichment, SSRF)
go test -run TestIntegrationChangeEvents ./pkg/services/changeevents/... ./pkg/tests/api/changeevents/...
make test-go-integration-postgres                             # with make devenv sources=postgres_tests,mysql_tests
pnpm exec jest --no-watch public/app/features/change-events
pnpm e2e:playwright e2e-playwright/change-events/change-events.spec.ts
make lint-go && pnpm typecheck && pnpm lint
```

Expected: all pass; the security table test (SC-003) reports zero rows written for every rejected case.

## Scenario 1 — Create a source and send a Generic delivery (US1, SC-001)

1. `POST /api/change-sources` with `{"name":"payments-ci","type":"generic","defaultLabels":[{"name":"env","value":"prod"},{"name":"team","value":"payments","locked":true}]}`
   → `201`, response contains `ingestUrl` and `secret` once.
2. `GET /api/change-sources/{uid}` → `secretMasked` only, no `secret`.
3. Write `body.json` = `{"kind":"deploy.started","deploymentId":"payments-api-2.14.3-prod","labels":{"service":"payments-api","team":"other"},"repository":"https://github.com/grafana/grafana","commits":["<a real public sha>"]}`
4. `curl -sS -X POST "$INGEST_URL" -H "X-Grafana-Signature: $(sign "$SECRET" body.json)" --data-binary @body.json`
   → `202 {"status":"accepted","eventId":…}`.
5. `GET /api/change-events/{eventId}` → labels `service=payments-api, env=prod, team=payments`; `ignoredOverrides` lists `team=other` (US1-7, edge case "Label overrides").
6. `GET /api/annotations?tags=change&tags=service:payments-api` → one org annotation (FR-020, FR-025).
7. Re-send the identical request within 5 minutes → `202 {"status":"duplicate"}`, no new annotation (FR-015).

## Scenario 2 — Authentication failures record nothing (US1-5/6, US6-2, SC-003)

| Request | Expected |
|---------|----------|
| No signature | `401` |
| Signature with `t` 6 minutes old | `401` |
| Body with `X-GitHub-Event: push` header on a Generic-only source | `403` |
| Body with top-level `"app": {}` and no token on a Generic-only source | `403` |
| 1.1 MB body | `413` |
| 700 requests in one minute | some `429` with `Retry-After` |

After each, `GET /api/change-sources/{uid}/events` shows no new events.

## Scenario 3 — GitHub delivery and ignored event (US1-2, US1-4)

Create a `github` source, then replay `pkg/services/changeevents/ingest/testdata/github/deployment.json` with
`X-GitHub-Event: deployment`, `X-GitHub-Delivery: <uuid>` and
`X-Hub-Signature-256: sha256=$(openssl dgst -sha256 -hmac "$SECRET" -hex < deployment.json | awk '{print $2}')`
→ `202 accepted`, kind `deploy.started`. Replay `star.json` with `X-GitHub-Event: star` → `202 ignored`.

## Scenario 4 — Dashboards, drawer, Explore, alert rule (US2, SC-004)

1. Create a dashboard with a custom variable `service` = `payments-api,checkout`; save. The **Changes** annotation is enabled.
2. Log in as a Viewer; open the dashboard with `service=payments-api`: the Scenario 1 marker shows; a `checkout` event does not; an event with no `service` label does.
3. Hover the marker: message, PR title/number, `+38/−12`, author (once enrichment finished).
4. Open the **Changes** drawer next to the time picker; filter by text; open the detail. As Viewer, **View raw delivery** and **Copy as curl** are absent and `GET /api/change-events/{id}/raw` returns `404`.
5. Explore → Grafana datasource → Annotations query, tag `change` → the event is listed.
6. Open an alert rule with label `service=payments-api` → "Changes in the last 6h" lists the event.

## Scenario 5 — Enrichment and host safety (US3)

1. Event with a public `github.com` commit → detail shows commit title, author, diff stat, PR (US3-1).
2. Event with `repository: "http://127.0.0.1:8080/acme/x"` on a source whose hosts are the defaults → `enrichment.status = host_not_allowed`, and a local listener (`nc -l 8080`) receives nothing (US3-3).
3. Add `http://127.0.0.1:8080` to allowed hosts with `enrichment_allow_internal_hosts = false` → blocked by the dialer; with `true`, a fake provider on that port answering `403 {"message":"bad scope"}` → detail shows `403` and the body (US3-4).
4. Send ten events with the same commit → `grafana_change_events_enrichment_requests_total{status_class="cached"}` increases by 9 (US3-5).

## Scenario 6 — Quiet during deploys (US4, SC-006)

1. Enable Quiet during deploys (window 15m). Values `30s` and `3h` are rejected by the form and API (US4-8).
2. Send `deploy.started` (Scenario 1 body) → Alerting → Silences shows one silence, matchers `service=payments-api`, `env=prod`, `team=payments` (no `change_*`), ends in 15 min, comment "Created by change source payments-ci for deployment payments-api-2.14.3-prod" plus event link.
3. Send it again → same silence, later end time; no second silence.
4. Send `deploy.finished` with the same `deploymentId` → silence expired.
5. Send `deploy.started` without `service` → marker recorded, no silence, detail `quiet.reason` explains.
6. 6-hour cap: covered by the `synctest` unit test for window math (`go test -run TestDeployWindow ./pkg/services/changeevents/deploywindow/`).

## Scenario 7 — Disable, delete, restore, rotate (US5)

1. Open a window (Scenario 6.2), then disable the source → next delivery `410`, silence expired.
2. Enable, delete → `410`; `GET /api/change-sources?state=deleted` lists it; restore → deliveries accepted, old events still there.
3. Rotate secret → deliveries signed with old and new secret both `202`; rotate again with `revokePrevious:true` → old secret `401`.

## Scenario 8 — Multi-org fan-out (US7, SC-007)

1. Create orgs B and C; make admin an Admin in both. Add B and C to the source's Also post to → both `pending`.
2. As a user who is only a Viewer in C, `PUT` the source adding C → `403`.
3. Switch to org B, `POST /api/change-sources/inbound/{linkId}/accept {"allowSilences":true}`.
4. Send a delivery → event visible in A and B, not C; in B the raw endpoint returns `404`.
5. Revoke in B → next delivery not in B; B's change-source silences expired.

## Scenario 9 — Provisioning (US9)

Copy the example in [contracts/provisioning.md](./contracts/provisioning.md) to `conf/provisioning/changesources/test.yaml`
(adjust org IDs), set the env var, restart → source exists, UI shows it as provisioned and read-only, `PUT` returns `403`.

## Scenario 10 — Toggle off

Set `changeEvents = false`, restart → ingest URL and `/api/change-sources` return `404`, Administration has no
Change events entry, existing change annotations still render through normal annotation queries.
