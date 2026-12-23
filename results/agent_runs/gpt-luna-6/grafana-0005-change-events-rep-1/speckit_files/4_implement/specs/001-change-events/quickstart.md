# Change Events Quickstart Validation

This guide describes end-to-end checks for the implementation produced from this plan. It is a validation guide, not an implementation or test-suite specification. See [the data model](data-model.md) and [HTTP contract](contracts/http-api.md) for field and response details.

## Prerequisites

- Grafana development environment with its normal SQLite-backed default, Go and Node versions pinned by the repository.
- A Grafana server administrator account and an organization with an administrator or delegated source writer.
- The `changeEvents` feature toggle enabled for preview. The feature must become enabled by default at GA.
- Optional: test GitHub/GitLab repositories, an Argo CD instance, and a GitHub/GitLab provider credential for enrichment.

Start Grafana from the repository root:

```bash
make run
```

Sign in at `http://localhost:3000`, open the active organization, and enable the public-preview `changeEvents` feature toggle if it is not already enabled. The toggle does not require a server restart.

For the API examples below, set `GRAFANA_URL` to the local server and `GRAFANA_TOKEN` to a token authorized for Change Events source writes:

```bash
export GRAFANA_URL=http://localhost:3000
export GRAFANA_TOKEN='<grafana-api-token>'
```

## 1. Create a source and validate sender setup

Open `/change-events` to manage sources, or use the versioned management API. Source reads require the `change-events.sources:read` permission and writes require `change-events.sources:write`; organization administrators receive both by default. Assign the fixed `fixed:change-events:reader` and `fixed:change-events:writer` roles to delegate access.

Create an enabled source with:

```bash
curl -sS -X POST "$GRAFANA_URL/api/change-events/v1/sources" \
  -H "Authorization: Bearer $GRAFANA_TOKEN" \
  -H 'Content-Type: application/json' \
  --data '{"name":"payments-production","formats":["generic"],"defaultLabels":{"service":"payments","environment":"production"}}'
```

The response is `201` and contains `source`, `deliveryUrl`, and a one-time `deliverySecret`. Confirm that:

- the source is organization-owned and the API response gives a one-time delivery secret and address;
- a manager can read configuration without seeing credentials;
- an organization member with annotation-read but no source-management permission can read events but cannot list or edit source configuration;
- an additional organization can be selected only when the manager belongs to it.

Call `POST /api/change-events/v1/sources/{sourceUid}/sample?format=generic` with a Generic JSON sample. The GitHub, GitLab, and Argo CD format adapters also accept representative provider payloads. Expect `200` with `{valid:true,event:...}`; invalid samples return `400` and never create an event.

## 2. Deliver and inspect a Generic change

Use an isolated source configured for `generic`, with default labels `service=payments` and `environment=staging`. Create a JSON payload using the example in [the Generic delivery contract](contracts/http-api.md#shared-source-url), then sign its exact bytes:

```bash
export SOURCE_UID='<source uid>'
export CHANGE_SECRET='<one-time source secret>'
export PAYLOAD_FILE=/tmp/change-event.json
cat > "$PAYLOAD_FILE" <<'JSON'
{
  "kind": "deploy_finished",
  "eventTime": "2026-12-22T12:00:00Z",
  "message": "Deploy payments 4.2.1",
  "deploymentId": "rollout-042",
  "labels": {"service": "payments", "environment": "production"},
  "repository": {"url": "https://github.com/example/payments", "commit": "abc123"},
  "commits": [{"sha": "abc123", "url": "https://github.com/example/payments/commit/abc123"}]
}
JSON
export SIGNATURE="sha256=$(openssl dgst -sha256 -hmac "$CHANGE_SECRET" "$PAYLOAD_FILE" | awk '{print $2}')"
curl -i -X POST "$GRAFANA_URL/api/change-events/v1/deliver/$SOURCE_UID" \
  -H 'Content-Type: application/json' \
  -H "X-Change-Events-Signature: $SIGNATURE" \
  --data-binary "@$PAYLOAD_FILE"
```

Expected: `202 Accepted` with `{deliveryId,status:"accepted"}`; one normalized event appears in `GET /api/change-events/v1/events?service=payments&environment=production`. A request with `X-Delivery-ID` can be safely retried: duplicate copies are not created. If a destination write keeps failing after the server's immediate retries, ingress returns `503` so the sender can retry with the same delivery ID. Verify delivery values override a default label with the same key and untouched defaults remain. Event detail includes the original body, receipt time, source snapshot, labels, and commit context. If enrichment is configured, verify available commit/change-request fields appear; if the provider is unavailable, verify the event remains queryable and shows a concise enrichment error.

## 3. Check filtering and dashboard/Explore visibility

Deliver one event each for two service labels, two environments, multiple kinds, and distinct times. Query `/api/change-events/v1/events?from=<unix-seconds>&to=<unix-seconds>&service=payments&environment=production&kind=deploy_finished&query=4.2.1` and verify only matching events are returned. Open a dashboard with a service variable and the Changes annotation; verify markers and the dashboard timeline follow selected service/environment and time range. Open Explore and verify its Changes drawer uses the selected time range and its search filters events. Open a new dashboard with a service variable and verify the Changes annotation default is enabled; verify an existing dashboard is unchanged.

Open event details from the dashboard and Explore. Verify formatted original request content is escaped/readable, and the replay command contains the event/source address but has a credential placeholder rather than a usable secret. Open an alert rule with a service label and verify matching changes from the prior six hours are shown.

## 4. Check provider authentication, unsupported events, limits, and rotation

- Send a supported GitHub delivery with a valid `X-Hub-Signature-256`; change one payload byte and verify it is rejected with no event.
- Send GitLab using the configured signature or shared-token mode and verify the documented auth path; send an old signed timestamp and verify rejection.
- Send a recognized but unsupported event type and verify `202` with ignored status and no stored event.
- Send a malformed and an unauthenticated delivery and verify rejection and no event.
- Exceed a test-configured per-source rate limit and verify `429` and no new event for rejected requests.
- Configure `[change_events] rate_limit_per_source_per_minute`, `max_sources_per_org`, and `recovery_period` in Grafana's INI file. A `max_sources_per_org` value of `0` removes the source count limit.
- Rotate the source credential; verify the previous credential works until the 24-hour expiry and the new credential works immediately. Verify only a source manager sees the newly returned secret.

For Argo CD, configure its source-specific URL. Verify a valid synchronization start/finish reaches the same normalized event stream; modify the URL token and verify rejection. Disable the source and verify the original Argo address immediately returns `410`.

## 5. Check quiet periods and multiple organizations

Enable quiet periods with a short test duration. Send a deployment start with a deployment ID and service/environment labels. Verify a matching Alertmanager silence is visible with source/deployment/event context and applies to the event's labels. Send another start with the same deployment ID and verify the end time extends to current time plus the configured duration. Send a matching finish and then a failure in separate runs; verify each closes its open silence immediately. Send a start without an ID and a finish for an unknown ID; verify both events are recorded and neither changes another silence.

Configure a second destination organization the source manager belongs to. Verify event and quiet-period copies are present in both organizations with the same labels. Remove the additional organization before the next delivery (or simulate a destination write failure): verify the owning organization still receives the event and the failing destination can be retried without duplicating successful copies. Verify source behavior continues after the creating user is removed from the organization.

## 6. Check lifecycle, provisioning, audit, metrics, and retention

- Disable, deliver, and verify `410` with no event.
- Soft-delete, deliver during recovery, and verify the event is accepted; restore and verify the pre-delete enabled/disabled state, settings, and history return.
- Advance a controlled cleanup clock or use an isolated test configuration to verify permanent purge after the configured recovery period. Verify event cleanup follows annotation retention.
- Provision a source from `$GF_PATHS_PROVISIONING/change-events/*.yaml` using the Grafana server process. Use environment substitution for credentials and keep the environment values outside the file:

  ```yaml
  uid: payments-production
  orgId: 1
  name: payments-production
  formats: [generic]
  deliverySecret: ${CHANGE_EVENTS_DELIVERY_SECRET}
  defaultLabels:
    service: payments
    environment: production
  ```

  Verify startup applies shared source validation, encrypts credentials through Grafana's secret service, and marks the source provisioned. Attempt to edit or rotate the provisioned source through the organization API and verify the operation is rejected.
- Verify audit records identify actor, organization, source, and operation for create/update/delete/restore/credential rotation.
- Inspect metrics for delivery outcomes, processing delay, enrichment outcome, and open quiet periods. Verify label sets are bounded and contain no source, organization, repository, deployment, or credential values.
- Under the acceptance load of 50 deliveries per second per instance, measure receipt-to-visible latency; p95 must remain below five seconds.

## Repository validation commands

Run the focused checks from the repository root:

```bash
go test ./pkg/services/changeevents/... ./pkg/services/provisioning/changeevents ./pkg/services/accesscontrol ./pkg/services/sqlstore/migrations
go test -run '^$' ./pkg/api ./pkg/server/...
bash -lc 'pnpm typecheck'
```

Migration tests that use SQL backend matrices follow Grafana's `TestIntegration*` convention. The current implementation has focused normalization, validation, and provisioning unit tests; the quickstart scenarios above cover the wider webhook and UI behavior.
