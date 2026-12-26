# Quickstart: Validating Change Events

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

This guide shows how to run the feature locally and prove each user story works. Request and response shapes are in [contracts/](./contracts/); tables and limits are in [data-model.md](./data-model.md).

## Prerequisites

- The repository's normal toolchain (Go from `go.mod`, Node from `.nvmrc`, GCC for SQLite).
- `curl`, `openssl`, `jq`.

## Setup

1. Enable the feature in `conf/custom.ini`:

   ```ini
   [feature_toggles]
   changeEvents = true
   ```

2. Start Grafana: `make run` (backend, `localhost:3000`, `admin`/`admin`) and `pnpm start` (frontend).
3. Create a second and third organization (**Administration → General → Organizations**) for the multi-organization checks, and a user who is Admin in organizations 1 and 2 and Viewer in 3.

Shell helpers used below:

```bash
G=http://localhost:3000
AUTH='admin:admin'

# Create a Generic source and keep its uid and secret
RESP=$(curl -s -u $AUTH -H 'Content-Type: application/json' \
  -d '{"name":"qs-generic","type":"generic","defaultLabels":{"env":"prod","team":"payments"}}' \
  $G/api/change-events/sources)
SRC=$(echo "$RESP" | jq -r .uid); SECRET=$(echo "$RESP" | jq -r .secrets.signingSecret)

# Send a signed Generic delivery
send() {  # $1 = JSON body
  TS=$(date +%s)
  SIG=$(printf '%s.%s' "$TS" "$1" | openssl dgst -sha256 -hmac "$SECRET" -hex | awk '{print $NF}')
  curl -s -o /dev/stderr -w '%{http_code}\n' -X POST \
    -H 'Content-Type: application/json' \
    -H "X-Grafana-Timestamp: $TS" -H "X-Grafana-Signature: v1=$SIG" \
    -d "$1" $G/api/change-events/ingest/$SRC
}
```

## Scenario 1: Connect a tool and see a change (story 1)

```bash
send '{"kind":"deploy.finished","message":"payments-api v2.14.3","labels":{"service":"payments-api","env":"staging"}}'
```

Expected: `202` with `status: "accepted"` and an `eventId`. Within 5 seconds:

```bash
NOW=$(($(date +%s)*1000))
curl -s -u $AUTH "$G/api/change-events/timeline?from=$((NOW-600000))&to=$NOW" | jq '.events[0].labels'
```

shows `{"service":"payments-api","env":"staging","team":"payments"}` (delivery label wins over the default).

Negative checks, each followed by the timeline call to confirm nothing new was recorded:

| Request | Expected |
|---|---|
| Same body with `X-Grafana-Signature: v1=00` | `401` |
| No signature headers | `401` |
| `X-Grafana-Timestamp` 10 minutes in the past, correctly signed | `401` |
| `ingest/does-not-exist` | `401`, identical body |
| Exactly the same request again (same timestamp and signature) | `202`, `status: "duplicate"`, no second event |
| Body larger than 1 MiB | `413` |
| A label value of 300 characters | `422` naming the field |
| More than 600 deliveries in a minute | `429` with `Retry-After` |

In the UI: **Administration → Change events → New source** shows the ingest address and the secret once, with copy buttons and tool instructions; **Send test event** produces an event marked as a test.

With `changeEvents = false` and a restart, the ingest address and `/api/change-events/*` return `404` and the navigation entry is gone.

## Scenario 2: See changes on dashboards, in Explore and next to alerts (story 2)

1. Send events for `service=payments-api` and `service=checkout`, in `env=prod` and `env=staging`, and one event with no `service` label.
2. Create a dashboard with a `service` variable. On first save the **Changes** annotation is present and enabled. With `service=payments-api` selected, markers appear for `payments-api` and for the event without a service, and none for `checkout`.
3. Open the **Changes** drawer next to the time picker; filter with free text. Do the same in Explore.
4. In Explore, run the Grafana data source annotations query with tag `change`.
5. Open an alert rule that has a `service` label: the "Changes in the last 6h" panel lists that service's events.
6. As a user without annotation read permission, `GET /api/change-events/timeline` returns `403`.
7. As an Editor, `POST /api/annotations` with `"tags":["change"]` returns `400`; nothing new appears in the drawer.
8. Share the dashboard publicly: no change markers are shown.

## Scenario 3: Commit context, raw delivery, copy as curl (story 3)

Enrichment tests use a local `httptest`-style stub in the Go test suite; manual validation against `github.com` needs a source with an enrichment token.

1. Send an event with `"commits":[{"repoUrl":"https://github.com/<org>/<repo>","sha":"<sha>"}]` to a GitHub-type source with a token. The event detail shows title, author, diff size and pull request.
2. Send an event whose commit names `https://internal.example.net/x/y`. The event shows "host not allowed"; no request leaves Grafana (check `grafana_changeevents_enrichment_requests_total{outcome="host_not_allowed"}`).
3. As Org Admin, open the event: **View raw delivery** shows the body; **Copy as curl** contains `<SIGNING_SECRET>` style placeholders and no secret.
4. As a Viewer, `GET /api/change-events/events/<uid>/raw` and `/curl` return `403` and the buttons are absent.
5. Send one delivery whose message contains `<script>alert(1)</script>`: it is accepted and the markup is displayed literally everywhere. Send another with a link `javascript:alert(1)`: it is refused (`422`).

## Scenario 4: Quiet during deploys (story 4)

1. Edit the source: enable Quiet during deploys (window 15 minutes). Setting 3 hours is rejected.
2. `send '{"kind":"deploy.started","message":"rollout","deploymentId":"d-1","labels":{"service":"payments-api"}}'`
3. **Alerting → Silences** lists a silence with matchers `service=payments-api`, `env=prod`, `team=payments`, the comment "Created by change source qs-generic for deployment d-1", a link to the event, ending in 15 minutes.
4. Send `deploy.started` again for `d-1` (new timestamp): the end time moves to now + 15 minutes.
5. Send `deploy.finished` for `d-1`: the silence is expired immediately.
6. Send `deploy.started` without `deploymentId`, and one without a `service` label: events are recorded, no silence is created.
7. Open a window, then disable the source: the silence ends.

## Scenario 5: Disable, rotate, delete, restore (story 5)

1. `POST /api/change-events/sources/$SRC/disable`, then `send ...` → `410`, nothing recorded.
2. Enable. `POST .../rotate-secret` with `{"target":"signing"}`: deliveries signed with the old and the new secret are both accepted. Rotate with `{"target":"signing","revokePrevious":true}`: the old secret gets `401`.
3. `DELETE /api/change-events/sources/$SRC`, then `send ...` → `410`. The source is listed under **Recently deleted**.
4. `POST .../restore`: settings and earlier events are back; a new delivery signed with the same secret is accepted.
5. `GET /api/change-events/sources` and `/sources/$SRC` contain no secret at any point.

## Scenario 6: Several tools on one source (story 6)

1. Create a GitHub-type source, then update `formats` to `["github","argocd"]`. The response shows the Argo CD ingest address once.
2. Send a GitHub `deployment_status` delivery signed with `X-Hub-Signature-256` → `202`.
3. Send an Argo CD body to the Argo CD address → `202`. Send the same body to the ordinary address → `401`.
4. On a source without the Argo CD format, send to `.../argocd/anything` → `401`.
5. Check the server log: the Argo CD address secret does not appear in request log lines.

## Scenario 7: Also post to (story 7)

1. As the user who is Admin in organizations 1 and 2 and Viewer in 3: `GET /api/change-events/target-orgs` lists organization 2 only.
2. Update the source with `alsoPostTo: [{"orgId":2}]` → accepted. With `[{"orgId":3}]` or `[{"orgId":999}]` → `403`, source unchanged.
3. Send a delivery: the event is in the timelines of organizations 1 and 2, not 3.
4. As an admin of organization 2: `GET /api/change-events/incoming-sources` lists the source with name and owning organization only; `DELETE` it and confirm the next delivery is written to organization 1 only.
5. Remove the configuring user's Admin role in organization 2 (after re-adding the target): fan-out continues.

## Scenario 8: Provisioning and limits (story 8)

1. Put a file as in [contracts/configuration.md](./contracts/configuration.md) under `conf/provisioning/change-sources/`, export the referenced environment variables and restart. The source exists in the named organization and accepts deliveries signed with the provisioned secret.
2. `PUT` or `DELETE` on it → `403` "managed by provisioning"; the UI shows it read-only.
3. Set `max_sources_per_org = 1`, restart, create a second source → `403`.
4. Set `enrichment_enabled = false`, restart, send an event with commits → no outgoing request, enrichment status `skipped`.

## Automated checks

```bash
# Backend unit tests
go test ./pkg/services/changeevents/... ./pkg/services/provisioning/changesources/...

# Touched existing packages
go test -run 'Annotation' ./pkg/api/
go test ./pkg/services/publicdashboards/internal/service/ ./pkg/services/annotations/...

# Store tests on the database matrix
make test-go-integration

# Frontend
pnpm exec jest --no-watch public/app/features/change-events
pnpm exec jest --no-watch public/app/plugins/datasource/grafana
pnpm typecheck && pnpm lint

# Lint and generated code
make lint-go
make gen-feature-toggles gen-go && git diff --exit-code
```

Expected: all pass; the last command produces no diff once generated files are committed.

## Performance check (SC-002)

Send 50 signed Generic deliveries per second for 5 minutes to one source (after raising `ingest_rate_limit_per_minute`) with a load tool of choice. Expected: 99% of responses under 150 ms; `grafana_changeevents_processing_lag_seconds` p99 under 5 seconds.
