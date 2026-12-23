# Quickstart: Change Events Validation

This guide defines end-to-end validation scenarios for the planned feature. Implementation-specific test names will be added during task planning. No production sender or Grafana user credential is needed for delivery.

## Prerequisites

- A Grafana development instance with the Change Events public-preview feature toggle explicitly enabled.
- One organization administrator to create a source and one reader who can view annotations.
- A local HTTP client such as `curl`; for provider flows, a disposable GitHub/GitLab/Argo CD webhook sender or captured fixture.
- The Change Events API/resource schema and endpoint details in [the API contract](contracts/change-events-api.md).

## Validate a Generic delivery and reader visibility

1. Create an organization-owned Generic source with `service=payments` and `environment=staging` defaults, with quieting disabled.
2. Copy the source signing secret to an environment variable and submit a Generic event with a timestamp within five minutes, a `service=checkout` override, a commit reference, and a link.
3. Confirm the receiver returns accepted only after durable persistence; poll the event search endpoint until the event is complete or visible.
4. Sign in as the annotation reader, search for `change` within the event time range, and filter by service, environment, and kind. Confirm that the delivery's `service=checkout` overrides the default while `environment=staging` remains.
5. Open the event. Confirm summary, labels, source, receipt time, exact body, commit/enrichment result, and a resend command using an environment-variable placeholder rather than a rendered secret.
6. Open a dashboard using the service variable `checkout`; confirm the organization marker is visible in the selected time range. Search `change` in Explore annotation search.

## Validate provider classification and rejection behavior

1. Deliver a supported GitHub deployment/status, GitLab deployment, or Argo CD sync fixture to the same source address.
2. Confirm the request header/body classification order follows FR-004 and the normalized event uses the source defaults.
3. Deliver a recognized but unsupported provider event and confirm it is acknowledged without a ChangeEvent.
4. Repeat with an invalid signature and an expired Generic timestamp; confirm rejection and no event record.
5. Retry a provider delivery with the same delivery ID; confirm one canonical event and one annotation projection per destination.

## Validate quieting and destination fan-out

1. Configure two permitted destination organizations, enable quieting, and set a short valid duration in a test instance.
2. Deliver a deployment start with `service=payments`, `environment=staging`, a deployment ID, and an internal change label.
3. Confirm an identifiable silence is created in the owning and destination organizations, matchers exclude internal labels, and the annotation projection appears in both.
4. Deliver another start with the same deployment ID and confirm the end time extends from the repeated start.
5. Deliver a matching finish or failure and confirm the silence expires immediately and links to the related event.

## Validate lifecycle, provisioning, and load controls

1. Rotate the signing credential; confirm the previous value works during the overlap and fails after 24 hours, while the new value works immediately.
2. Disable the source and confirm subsequent deliveries receive unavailable responses without event creation.
3. Delete the source and confirm deliveries continue during its recovery period; restore it and verify source UID, settings, and event history. Exercise purge only with a controllable test clock/retention setting.
4. Apply a file-provisioned source and confirm it has no dependency on the provisioning user's continued membership. Confirm instance limits prevent source creation past configured values.
5. Send a sustained 50 deliveries/second instance-wide workload across multiple sources. Verify at least 95% of valid deliveries are visible within five seconds and per-source excess above 600/minute is rate-limited by default.
6. Inspect metrics and confirm they report format/result, worker lag, enrichment provider/status, and open windows without source-specific labels.

## Repository regression coverage

The automated checks cover the acceptance behavior with service and controller test stores:

- `go test ./apps/changeevents/pkg/...` covers provider classification and signatures, normalization, deduplication, lifecycle and rate limits, search permissions, projections, quieting, and the concurrent delivery check.
- `go test ./pkg/services/provisioning/changeevents ./pkg/services/featuremgmt ./pkg/registry/apps/...` covers provisioning parsing/ownership, feature-toggle defaults, and app registration.
- `pnpm exec jest --no-watch --runInBand public/app/features/change-events public/app/features/explore/changeAnnotations.test.ts public/app/features/dashboard-scene/scene/ChangeAnnotations.test.tsx public/app/features/alerting/unified/components/rule-viewer/RecentChanges.test.tsx` covers the source and event UI, Explore, dashboard, and alert-rule surfaces.

`TestConcurrentGenericDeliveriesAreStoredWithinFiveSeconds` sends 50 signed deliveries concurrently through the ingestion service and verifies all are stored within five seconds. It uses in-memory test stores, so it checks service behavior and response-path latency; run the live instance scenarios above to measure app-platform storage and sustained instance throughput.
