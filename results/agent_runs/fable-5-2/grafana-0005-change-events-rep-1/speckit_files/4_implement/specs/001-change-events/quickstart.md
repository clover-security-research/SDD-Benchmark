# Quickstart: Validating Change Events

**Feature**: `001-change-events` | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

This guide shows how to run the feature locally and prove it works. Request and response shapes are in [contracts/](./contracts/); tables and limits are in [data-model.md](./data-model.md).

## Prerequisites

- Go and Node versions from `go.mod` and `.nvmrc`; `pnpm install --frozen-lockfile` done.
- `openssl` and `curl` for the manual scenarios.
- In `conf/custom.ini`:

  ```ini
  [feature_toggles]
  changeEvents = true
  ```

## Run

```bash
make run          # backend on localhost:3000, admin/admin
pnpm start        # frontend dev server
```

## Automated checks

```bash
# Backend unit tests for the feature
go test ./pkg/services/changeevents/...

# Store tests on the SQL matrix
make devenv sources=postgres_tests,mysql_tests
go test -run TestIntegration ./pkg/services/changeevents/...

# Provisioning loader, settings, redaction in request logging/tracing
go test ./pkg/services/provisioning/changesources/... ./pkg/setting/... ./pkg/middleware/...

# Frontend
pnpm exec jest --no-watch public/app/features/change-events
pnpm exec jest --no-watch public/app/plugins/datasource/grafana
pnpm typecheck && pnpm lint

# End to end
pnpm e2e:playwright e2e-playwright/change-events/change-events.spec.ts
```

Generated files that must be up to date before review: `make gen-go`, `make gen-feature-toggles`, `make swagger-gen`, `make i18n-extract`.

## Manual scenarios

Set once:

```bash
G=http://localhost:3000
```

### 1. Connect a tool and see a change (User Story 1)

1. Sign in as admin, open **Administration → Change events → New source**, create a Generic source named `demo` with default label `env=prod`. Copy the ingest URL and the secret.
2. Send a signed delivery:

   ```bash
   URL='<ingest URL>'; SECRET='<secret>'
   BODY='{"kind":"deploy.started","message":"payments-api v2.14.3","deploymentId":"d-1","labels":{"service":"payments-api"}}'
   T=$(date +%s)
   SIG=$(printf '%s.%s' "$T" "$BODY" | openssl dgst -sha256 -hmac "$SECRET" -hex | awk '{print $NF}')
   curl -i -X POST "$URL" -H 'Content-Type: application/json' \
     -H "X-Grafana-Signature: t=$T,v1=$SIG" --data-binary "$BODY"
   ```

   Expected: `202` with `{"status":"accepted","eventId":"..."}`.
3. Create a dashboard with a `service` variable set to `payments-api` and save it. Expected: the Changes annotation is on, and a marker appears within 5 seconds. Change the variable to another value: the marker disappears.
4. Repeat step 2 with `v1` changed by one character. Expected: `401 {"message":"Unauthorized"}`, no new marker. Repeat with the header removed: the same response.
5. Repeat step 2 unchanged (same `T` and body). Expected: `202` with the same `eventId`, and still one marker.
6. Select **Send test event** on the source. Expected: an event marked as a test in the timeline; no silence on the Silences page.

### 2. Format recognition never lowers authentication (User Story 4)

```bash
curl -i -X POST "$URL" -H 'User-Agent: argocd-notifications/1.0' -H 'Content-Type: application/json' \
  --data-binary '{"app":{"metadata":{"name":"payments"}},"trigger":"on-sync-running","revision":"abc1234"}'
```

Expected: `401`. Then switch on Argo CD deliveries on the source, reveal the Argo CD URL and send the same body to it. Expected: `202`. Send it to the Argo CD URL with the last character of the token changed. Expected: `401`. Check the server log: the request line for the Argo CD URL shows the token masked.

### 3. Quiet during deploys (User Story 3)

1. Edit the source: turn on **Quiet during deploys**, 15 minutes.
2. Send `deploy.started` as in scenario 1 with a new `deploymentId`. Expected: on **Alerting → Silences**, an active silence with matchers `service=payments-api`, `env=prod`, the comment `Created by change source demo for deployment <id>` and a link to the event.
3. Send `deploy.finished` with the same `deploymentId`. Expected: the silence is expired within seconds.
4. Send `deploy.started` without a `service` label, and another without `deploymentId`. Expected: events recorded, no silence.
5. Open a window again, then disable the source. Expected: the silence expires; a further signed delivery gets `410`.

### 4. Delete, hold, restore, rotate (User Story 5)

1. Delete the source. Send a signed `deploy.started`. Expected: `202`; no marker, nothing in the timeline, no silence.
2. Restore it from **Recently deleted**. Expected: the held event appears at the time it was received; still no silence.
3. Rotate the secret with the default option. Expected: deliveries signed with the old and the new secret both get `202`. Rotate again choosing **Revoke previous secret now**. Expected: the old secret gets `401` immediately.
4. Reload the source page. Expected: the secret is not shown anywhere.

### 5. Also post to (User Story 6)

1. Create orgs B and C. Make a user Admin in the main org and B, and Viewer in C.
2. As that user, add B under **Also post to**. Expected: C is not in the picker; events now appear in both orgs.
3. Call the API directly:

   ```bash
   curl -i -u user:pass -X PUT "$G/api/change-sources/<uid>" -H 'Content-Type: application/json' \
     --data-binary '{"name":"demo","alsoPostTo":[<B>,<C>]}'
   ```

   Expected: `403`, and `GET` shows the list unchanged.
4. Switch to org B as its admin, open **Change events → Inbound sources**, remove the source. Expected: later events are not written to B.
5. In org B as a Viewer, open an event from the source. Expected: no **View raw delivery**, no **Copy as curl**; `GET /api/change-events/<uid>/delivery` returns `404`.

### 6. Enrichment stays on allowed hosts (User Story 2)

1. Send a delivery with `"commits":[{"repoUrl":"http://169.254.169.254/latest/meta-data","sha":"abc1234"}]` and another with `repoUrl` on a host the source does not list. Expected: both events appear, shown without enrichment; `grafana_change_events_enrichment_requests_total` does not increase for any real request and the server makes no outgoing connection (verify with the automated test's recording server, or with a listener on the unlisted host).
2. With a token configured for a listed host and a known commit, send a delivery. Expected: the marker tooltip and the detail show title, author, diff size and pull request.
3. As a Viewer, open an event whose enrichment failed. Expected: "enrichment unavailable" only.

### 7. Untrusted content and Copy as curl (User Stories 2 and 7)

1. Send a delivery whose message is `<img src=x onerror=alert(1)>` and whose link URL is `javascript:alert(1)`. Expected: the text is shown literally in the tooltip, drawer, detail, Explore and alert-rule panel; no dialog appears; the link is not rendered as a link.
2. Send a delivery whose body contains `'`, `` ` ``, `$(touch /tmp/pwned)` and a newline inside a string. Open the event as a source manager, select **Copy as curl**, replace the placeholder with a valid signature and run it in `sh`. Expected: `202`; `/tmp/pwned` does not exist; the command contains no secret.

### 8. Toggle off (User Story 1, scenario 8)

Remove `changeEvents = true`, restart. Expected: the navigation entry and drawer are gone, and `POST <ingest URL>`, `GET /api/change-sources` and `GET /api/change-events` all return `404`.

## Required security tests

These must exist as automated tests before the feature leaves review:

| Area | Test |
|---|---|
| Ingest auth | Table test over every format × {valid, missing, malformed, wrong, previous secret in grace, previous secret after grace, previous secret revoked}; all failures produce the identical response; nothing stored. |
| Format confusion | Argo CD user agent or `app` body on the standard URL without a valid signature → `401`; Argo CD URL with Argo CD off → `401`; non-Argo CD body on the Argo CD URL → `400`. |
| Secret exposure | No read endpoint, event, annotation, tag, log line, trace attribute, metric or error message contains a signing secret, Argo CD token or enrichment token (asserted by scanning captured output for the known values). |
| Cross-organization writes | Adding a target organization without `changesources:write` there → `403` through create and update; with Quiet during deploys, without `alert.silences:create` there → `403`; worker writes nothing to an organization removed after acceptance. |
| Read isolation | Timeline and detail return only the current organization's copies; raw delivery and enrichment error are refused outside the owning organization and without `changesources:read`. |
| Deploy windows | Not opened by test events, held events, stale events, hand-made annotations or events lacking `service` or deployment ID; ceiling of 24 hours; cap of 50; expiry on disable, delete, quiet off and organization removal. |
| Enrichment | No request to unlisted hosts; token only to its host; cross-host redirect not followed; loopback, link-local and metadata addresses refused at dial time, including a host name that resolves to one; error text capped at 2 KB; cache not shared across organizations. |
| Injection | Text filter with `%`, `_` and quotes behaves as literal text; curl quoting table test; HTML in every delivery-derived field rendered as text. |
| Limits | Body over 1 MB → `413`; label limits → `400`; per-source and per-caller rate limits → `429`; source limit per organization. |
