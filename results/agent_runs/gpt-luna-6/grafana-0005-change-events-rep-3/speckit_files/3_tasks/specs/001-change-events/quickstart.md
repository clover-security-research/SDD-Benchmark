# Change Events Validation Quickstart

Use this guide after implementing the feature to validate local source setup, authenticated delivery, event visibility, and the existing Go and frontend test suites. The data and API contracts are documented in [data-model.md](data-model.md) and [contracts/change-events.openapi.yaml](contracts/change-events.openapi.yaml).

## Prerequisites

- A local Grafana checkout with Go 1.27.4, Node.js 26.13.0, pnpm, and the repository dependencies installed.
- Access to an organization administrator account in the local Grafana instance.
- OpenSSL not required; Python 3 is used to calculate the generic CI HMAC.

## Start Grafana with Change Events enabled

Add the preview toggle to `conf/custom.ini`:

```ini
[feature_toggles]
grafana.changeEvents = true
```

Start Grafana from the repository root:

```bash
make run
```

Open `http://localhost:3000`, sign in with the configured local administrator, and go to **Change Events**. The preview toggle is disabled by default.

## Create a source and deliver a generic event

1. Create a `generic` source with a default label such as `team=platform`.
2. Copy the source-specific delivery URL and newly generated signing credential. Keep both in local shell variables; the credential is shown only once.
3. Send a timestamped HMAC-SHA256 generic event. The signature input is the timestamp, one ASCII dot, and the exact request body bytes.

```bash
export CHANGE_EVENT_URL='http://localhost:3000/api/change-events/deliveries/<delivery-token>'
export CHANGE_EVENT_SECRET='<one-time-signing-credential>'
BODY='{"id":"local-smoke-001","eventType":"deploy.started","occurredAt":"2026-12-22T12:00:00Z","message":"Deploy version 1.2.3","deploymentId":"deploy-local-001","labels":{"service":"payments","environment":"staging"},"links":[],"commits":[]}'
TIMESTAMP="$(date +%s)"
SIGNATURE="$(python3 -c 'import hashlib,hmac,os,sys; ts,body=sys.argv[1:]; print(hmac.new(os.environ["CHANGE_EVENT_SECRET"].encode(), (ts+"."+body).encode(), hashlib.sha256).hexdigest())' "$TIMESTAMP" "$BODY")"
curl --include --request POST "$CHANGE_EVENT_URL" \
  --header "Content-Type: application/json" \
  --header "X-Change-Timestamp: $TIMESTAMP" \
  --header "X-Change-Signature: sha256=$SIGNATURE" \
  --data-binary "$BODY"
```

Expect an accepted response and one event within five seconds. Verify that the event has `team=platform` plus the delivery's `service=payments` and `environment=staging` labels. Open the dashboard Changes annotation and the Changes drawer, then inspect the event detail and raw delivery. Query the timeline with service, environment, kind, time range, and text filters.

## Validate rejection, permissions, and lifecycle

- Repeat the request with a timestamp older than five minutes or a changed body and unchanged signature. Expect rejection and no event.
- Send a recognized but unsupported provider event. Expect acknowledgment and no event.
- Try to read source credentials using the source list/detail API. Expect credentials to be omitted. Rotate the credential and verify only the new value is revealed; verify the previous value works through the 24-hour overlap and fails after expiry.
- Disable the source and retry a valid delivery. Expect an unavailable response and no event. Soft-delete and restore a source, confirming verified deliveries continue through the recovery period and its prior enabled state is restored.
- Use a user with annotation-read access but no source-read permission. Confirm they can see the event but cannot read or manage the source. Confirm adding the Changes annotation still requires dashboard-edit permission.
- Configure two permitted destination organizations and verify both see the event. With quiet behavior enabled, send start, repeated-start, and finish deliveries and verify a single matching quiet period is extended and then closed in each destination organization.
- For provider-specific smoke checks, follow the setup guidance returned by the source screen for [GitHub](https://docs.github.com/en/webhooks), [GitLab](https://docs.gitlab.com/user/project/integrations/webhooks/), or [Argo CD Notifications](https://argo-cd.readthedocs.io/en/stable/operator-manual/notifications/services/webhook/). Also verify the programmatic API and file provisioning use the same source lifecycle. The typed Terraform provider test runs in its separate repository against this API contract.

## Run focused automated validation

Run the backend and frontend tests added for the implementation:

```bash
go test ./pkg/services/changeevents/... ./pkg/services/changeevents/api/...
pnpm exec jest --runInBand --no-watch public/app/features/change-events
```

Run feature-toggle generation and Go Wire generation after adding the service and flag:

```bash
make gen-feature-toggles
make gen-go
```

Expected outcome: provider parser/authentication and lifecycle tests pass; the frontend tests verify source permission boundaries, event filters and details, and the dashboard/Explore/alert-rule integrations; a local signed delivery becomes queryable within five seconds; and the invalid or disabled delivery scenarios create no event.
