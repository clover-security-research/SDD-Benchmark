# Quickstart: Validating Change Events

How to run the feature locally and prove each user story works. Interfaces are defined in
[contracts/](./contracts/); storage in [data-model.md](./data-model.md).

## Prerequisites

- Go and Node versions pinned in `go.mod` and `.nvmrc`; GCC for SQLite.
- `pnpm install --frozen-lockfile`
- `conf/custom.ini`:

  ```ini
  [feature_toggles]
  changeEvents = true
  ```

- A second organization (for the multi-org scenario): Administration → General → Organizations.

## Run

```bash
make run        # backend on localhost:3000, admin/admin
pnpm start      # frontend dev server (login shell)
```

## Automated checks

```bash
# Backend unit tests (formats, authentication, labels, deploy-window state machine, enrichment guard)
go test ./pkg/services/changeevents/...

# Store and API tests that need the database matrix
go test -run TestIntegration ./pkg/services/changeevents/...

# Provisioning reader
go test ./pkg/services/provisioning/changesources/...

# Frontend
pnpm exec jest --no-watch public/app/features/change-events

# Lint and generated code are up to date
make lint-go && pnpm lint && pnpm typecheck
make gen-go gen-feature-toggles swagger-gen i18n-extract && git diff --exit-code
```

## Manual scenarios

Set once:

```bash
G=http://localhost:3000
AUTH='admin:admin'
```

### 1. Create a source and receive deliveries (User Story 1)

```bash
curl -s -u $AUTH -H 'Content-Type: application/json' $G/api/change-sources \
  -d '{"name":"payments-ci","type":"generic","defaultLabels":{"env":"prod","team":"payments"}}'
```

Expected: 201 with `source.uid`, `source.ingestUrl` and `credentials.signingSecret`. Save them as
`UID` and `SECRET`. A following `GET $G/api/change-sources/$UID` contains no secret.

Signed Generic delivery:

```bash
BODY='{"kind":"deploy.started","message":"payments-api v2.14.3","deploymentId":"d-1","labels":{"env":"staging","service":"payments-api"}}'
TS=$(date +%s)
SIG=$(printf '%s.%s' "$TS" "$BODY" | openssl dgst -sha256 -hmac "$SECRET" -hex | awk '{print $NF}')
curl -i -X POST $G/api/change-events/ingest/$UID \
  -H "X-Grafana-Timestamp: $TS" -H "X-Grafana-Signature: sha256=$SIG" --data-binary "$BODY"
```

Expected: `202` with an `eventUid`; within 5 s
`GET $G/api/change-events?from=<ms>&to=<ms>` (as admin) returns it with labels
`env=staging, team=payments, service=payments-api`.

Negative checks — each must return the stated status and add nothing to the timeline:

| Request | Expected |
|---|---|
| same request with a wrong signature | 401 |
| same request with no signature headers | 401 |
| timestamp 10 minutes old, correctly signed | 401 |
| unsigned body `{"app":{…}}` with `User-Agent: argocd-notifications` on the standard URL | 401 |
| `X-GitHub-Event: deployment` with a valid GitHub signature (source accepts only Generic) | 401 |
| unknown UID | 404 |
| body of 2 MB | 413 |
| identical request repeated | 202 with the same `eventUid`; still one event |
| toggle off, any route | 404 |

Press **Send test event** on the source page (or `POST /api/change-sources/$UID/test`): a test
event appears in the timeline marked as a test.

### 2. See changes (User Story 2)

- Create a dashboard with a `service` variable set to `payments-api`: the Changes annotation is on
  and shows the marker; an event for another service is not shown; an event without a `service`
  label is.
- Open the Changes drawer on the dashboard and in Explore; filter by text.
- Open an alert rule with label `service=payments-api`: the "Changes in the last 6h" panel lists the event.
- Sign in as a Viewer: markers and drawer work; event detail shows no **View raw delivery** or
  **Copy as curl**; `GET /api/change-events/<eventUid>/delivery` answers 403/404;
  `GET /api/change-sources` answers 403.

### 3. Enrichment (User Story 3)

- Send a delivery with `commits: [{"repo":"https://github.com/grafana/grafana","sha":"<real sha>"}]`:
  title, author and diff size appear on the event.
- Send one with `repo` set to `http://127.0.0.1:3000/x/y` and to `http://169.254.169.254/x/y`: the
  event is recorded with enrichment "skipped: host not approved"; the server log and a local
  listener show no outgoing request.
- Set `enrichment_enabled = false`, restart, repeat the first delivery: no outgoing request.

### 4. Quiet during deploys (User Story 4)

Enable the option on the source (15 minutes), then send, for `deploymentId` `d-2` with a `service` label:

| Delivery | Expected on Alerting → Silences |
|---|---|
| `deploy.started` | one silence, matchers = event labels, ends in 15 min, comment names source and deployment, link to the event |
| `deploy.started` again | same silence, end moved to now + 15 min |
| `deploy.finished` | silence expired |
| `deploy.started` without `service` label | no silence; event detail says why |
| `deploy.finished` for an unknown `deploymentId` | no change |

Disable the source while a window is open: the silence expires within 5 s and further deliveries get 410.

### 5. Lifecycle (User Story 5)

Rotate (default) → both secrets accepted; rotate with `revokePrevious: true` → old one gets 401.
Disable → 410. Enable → 202. Delete → 410 and listed under Recently deleted. Restore → same UID,
same secret, 202 again, earlier events still present. As an Editor, every management call → 403.

### 6. Several tools on one source (User Story 6)

Update the source with `acceptedFormats: ["generic","argocd"]`; the response reveals
`argoCDIngestUrl` once. An unsigned Argo CD notification body posted to that URL → 202; the same
body posted to the standard URL → 401. Check the Grafana log: the token segment is not present.

### 7. Also post to (User Story 7)

As a user who is Admin in orgs 1 and 2 and Viewer in org 3:
`PUT` the source with `alsoPostTo: [2]` → 200, and the next event appears in both orgs.
`PUT` with `alsoPostTo: [2,3]` → 403 and the stored list is still `[2]`.
In org 2, `GET /api/change-sources/inbound` lists the source without credentials;
`DELETE /api/change-sources/inbound/$UID` stops events arriving in org 2.

### 8. Provisioning (User Story 8)

Place a file as in [contracts/provisioning-and-config.md](./contracts/provisioning-and-config.md)
under `conf/provisioning/changesources/`, restart: the sources exist, are marked provisioned, and
`PUT`/`DELETE` on them answer 403.

## Observability check

`curl -s $G/metrics | grep grafana_change_events_` shows the four metric families; no label value
contains a source UID.
