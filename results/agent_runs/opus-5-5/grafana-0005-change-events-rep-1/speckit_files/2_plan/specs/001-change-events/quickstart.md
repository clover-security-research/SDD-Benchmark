# Quickstart: Validating Change Events

**Feature**: `001-change-events` | Related: [contracts/](./contracts/), [data-model.md](./data-model.md)

This guide proves the feature end to end on a local build. Request and response shapes are in the contracts; this file only lists the scenarios and what each should show.

## Prerequisites

- **Toolchain**: Go and Node as pinned in `go.mod` and `.nvmrc`. Run `pnpm install --frozen-lockfile`.
- **Feature flag and config**: `conf/custom.ini`:

  ```ini
  [feature_toggles]
  grafana.changeEvents = true

  [change_events]
  max_deliveries_per_minute_per_source = 600
  ```

- **Run Grafana**: `make run` (backend, admin/admin) and `pnpm start` (frontend).
- **Tools**: `curl`, `openssl`, `jq`.
- **Second org (optional)**: for multi-org checks, create org 2 and add `admin` to it as Admin.

## Automated checks

```bash
# Format parsing, signatures, mapping, labels, tags, windows, enrichment (unit; synctest for time)
go test ./apps/changeevents/...

# Wiring, RBAC mapping, provisioning, settings
go test ./pkg/registry/apps/changeevents/... ./pkg/services/provisioning/changesources/... ./pkg/setting/ -run ChangeEvents
go test ./pkg/services/authz/rbac/ -run Mapper

# End-to-end API (SQLite; CI also runs the DB matrix)
go test ./pkg/tests/apis/changeevents/ -run TestIntegrationChangeEvents

# Frontend
pnpm exec jest --no-watch public/app/features/change-events public/app/plugins/datasource/grafana \
  public/app/features/dashboard-scene/scene/changes public/app/features/alerting/unified/components/rule-viewer

pnpm typecheck && pnpm lint && make lint-go

# E2E
pnpm e2e:playwright e2e-playwright/various-suite/change-events.spec.ts
```

**Expected**: every check passes.

## Manual scenarios

Set `BASE=http://localhost:3000/apis/changeevents.grafana.app/v0alpha1/namespaces/default` and authenticate the management calls with `-u admin:admin`.

### 1. Connect a source and receive a GitHub delivery (Story 1)

1. In the UI, go to **Administration → Plugins and data → Change events → New source**. Type GitHub, name `payments-ci`, labels `env=prod`, `team=payments`. Save.
   - **Expect**: the ingest URL is shown, the secret is shown once, and GitHub setup instructions appear.
2. Copy the ingest URL into `$URL` and the secret into `$SECRET`. Send a signed `deployment` delivery:

   ```bash
   BODY='{"deployment":{"id":42,"sha":"9f2c1e7","environment":"prod","description":"payments-api v2.14.3"},"repository":{"html_url":"https://github.com/acme/payments","default_branch":"main"},"sender":{"login":"luis.m"}}'
   SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "$SECRET" -hex | sed 's/^.* //')
   curl -s -X POST "$URL" -H 'Content-Type: application/json' -H 'X-GitHub-Event: deployment' \
     -H "X-Hub-Signature-256: sha256=$SIG" --data "$BODY"
   ```

   - **Expect**: `202 {"status":"accepted","eventId":…}`.
   - Within 5 s, `curl -u admin:admin 'localhost:3000/api/annotations?tags=change'` returns an annotation with tags `change`, `change_kind:deploy.started`, `env:prod` and `change_source:<uid>`.
3. Repeat with a wrong signature.
   - **Expect**: `401`, and no new annotation.
4. Send `X-GitHub-Event: star` with a valid signature.
   - **Expect**: `202 {"status":"ignored"}`, and no annotation.
5. Click **Send test event**.
   - **Expect**: the event appears in the form's status area and has `data.changeEvent.test=true`.
6. Send a Generic delivery with `labels.env=staging`.
   - **Expect**: the event label is `env=staging` and `team=payments` is kept.

### 2. Format spoofing and Argo CD (Edge cases, FR-022)

1. On the GitHub source from scenario 1, POST `{"app":{…},"trigger":"on-deployed"}` with no signature headers.
   - **Expect**: `401`.
2. Create an Argo CD source (unsigned allowed by default) and POST the same body.
   - **Expect**: `202`.
3. Switch "Allow unsigned Argo CD deliveries" off and repeat.
   - **Expect**: `401` without `X-Grafana-Token`, and `202` with it.

### 3. Generic replay protection

Sign a Generic body with `t` set to 6 minutes ago.

**Expect**: `401`. With the current `t`: `202`.

### 4. Dashboards, drawer, Explore, alert rule (Story 2)

1. Create a dashboard with a custom variable `service` (`payments-api,search`) and save it.
   - **Expect**: **Dashboard settings → Annotations** lists "Changes", enabled.
2. Seed events for `payments-api` and `search`, plus one event with no `service` label, via Generic deliveries.
   - **Expect**: with `$service=payments-api`, the markers show only `payments-api` and the unlabelled event.
   - **Expect**: hovering a marker shows the one-line summary.
3. Open the **Changes** button next to the time picker.
   - **Expect**: newest-first list, and the free-text filter narrows results.
   - **Expect**: event detail shows labels, source and **View raw delivery** (pretty JSON).
   - **Expect**: as admin, **Copy as curl** contains `<SIGNATURE_PLACEHOLDER>` and no secret.
4. Sign in as a Viewer.
   - **Expect**: markers and drawer work, and **Copy as curl** is absent.
   - **Expect**: `GET $BASE/changesources` returns `403`.
5. In Explore, use the `-- Grafana --` datasource annotations query with tag `change`.
   - **Expect**: the events are listed.
6. Create an alert rule with label `service=payments-api` and open its detail page.
   - **Expect**: "Changes in the last 6h" lists the events.
7. Remove the Viewer's `annotations:read` (custom role).
   - **Expect**: no changes appear on any surface, and `GET $BASE/changes` returns `403`.

### 5. Enrichment (Story 3)

1. Send an event that references a public `github.com` commit with an associated PR.
   - **Expect**: within a few seconds the detail shows the PR number and title, author, and +/−.
2. Send an event whose `repositoryUrl` host is `git.example.invalid`, which is not listed.
   - **Expect**: the detail says the host is not allowed for enrichment.
   - **Expect**: `grafana_change_events_enrichment_requests_total{result="not_allowed"}` increments.
3. Send the same commit 10 times with different `env` labels.
   - **Expect**: `grafana_change_events_enrichment_requests_total{result="success"}` increments once; the rest are `cache_hit`.

### 6. Quiet during deploys (Story 4)

1. Enable Quiet during deploys (15 min) on the source. Send Generic `deploy.started` with `deploymentId=D` and labels `service=payments-api, env=prod`.
   - **Expect**: **Alerting → Silences** shows an active silence with matchers `service=payments-api` and `env=prod`.
   - **Expect**: the comment reads "Created by change source payments-ci for deployment D".
2. Send `deploy.started` for `D` again.
   - **Expect**: the silence end moves to now + 15 min.
3. Send `deploy.finished` for `D`.
   - **Expect**: the silence is expired within 5 s.
4. Send `deploy.started` without `service`.
   - **Expect**: no silence, and the event note explains why.
5. Turn the setting off and send `deploy.started`.
   - **Expect**: no silence.

### 7. Multi-org fan-out (Story 5)

1. In org 1, set **Also post to** = org 2 (admin is Admin in org 2). Send a delivery.
   - **Expect**: `GET /api/annotations?tags=change` in org 2 returns the event with identical labels.
2. As a user who is only a Viewer in org 2, PATCH `alsoPostTo: [2]`.
   - **Expect**: `403`. The picker (`postabletargets`) does not list org 2.
3. In org 2, open **Change events → Inbound**.
   - **Expect**: the org 1 source is listed.
   - **Expect**: Remove takes org 2 out of its `alsoPostTo`.

### 8. Lifecycle (Story 6)

1. **Rotate** the secret.
   - **Expect**: deliveries signed with either the old or the new secret return `202`.
   - **Expect**: after 24 h, the old secret returns `401`. Verify with the synctest unit test; do not wait.
2. **Disable**, then deliver.
   - **Expect**: `410`, no annotation, and open windows expired.
3. **Delete**, then deliver.
   - **Expect**: `202 {"status":"held"}`, with no annotation and no silence.
4. **Restore** from Recently deleted.
   - **Expect**: the dialog shows "1 held delivery". **Replay** creates the event with its original received time.
5. Purge: `kubectl`-style `DELETE` on an active source.
   - **Expect**: `409`. After moving it to deleted, `DELETE` succeeds and the ingest URL returns `404`.

### 9. Provisioning (Story 7)

1. Copy `conf/provisioning/changesources/sample.yaml` to the provisioning path, set `orgId` and the env secret, and restart.
   - **Expect**: the source exists and is read-only in the UI.
   - **Expect**: a PATCH through the API returns `403` "source is provisioned".

### 10. Limits

| Check | Expect |
|---|---|
| Body > 1 MB | `413` |
| 700 deliveries in one minute to one source | about 100 get `429`; another source unaffected |
| `windowMinutes: 0` or `121` | `422` |
| Duplicate title | `409` |
| 101st source (limit 100) | `403` |
| Flag off, then restart | ingest `404`, nav item hidden, old change annotations still visible on dashboards |

### 11. Performance spot check (SC-002)

With 50 rps of Generic deliveries sustained for 2 minutes (`hey` or `k6`):

- **Expect**: p99 of `grafana_change_events_delivery_duration_seconds` < 150 ms.
- **Expect**: `grafana_change_events_worker_lag_seconds` p99 < 5 s.
