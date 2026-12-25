# Validate Change Events after implementation

Use the Go and Node versions pinned in the checkout, GCC, pnpm, curl, jq and OpenSSL. Start with a disposable Grafana database, an org administrator, an annotation reader and a Grafana-managed alert rule labeled service=payments and env=prod. For the fan-out scenario also create 14 destination orgs and one unrelated control org.

## Start Grafana

From the repository root in separate login shells:

```bash
GF_FEATURE_TOGGLES_ENABLE=changeEvents make run
```

```bash
pnpm install --frozen-lockfile
pnpm start
```

Open Administration → Change events. Create payments-ci with the payments/prod defaults, link the payments dashboard, configure a 15-minute quiet window and use **Test delivery**. Follow the generated instructions for GitHub, GitLab, Argo CD and Generic in four setup trials. Verify that each tester can see their test event from one source form without issuing a Grafana user token. Send a GitHub default-branch push and an Argo rollout to the same source. Inspect the detected formats, shared UID and label overrides.

## Send a signed Generic event

Copy the source's public ingest URL and signing secret when creating it. In Bash, run:

```bash
read -rp 'Public ingest URL: ' ingest_url
read -rsp 'Signing secret: ' signing_secret && echo
body='{"kind":"deploy.started","message":"Payments rollout v2","deploymentId":"wave-1","labels":{"service":"payments","env":"prod"}}'
send_change() {
  timestamp=$(date +%s)
  signature=$(printf '%s.%s' "$timestamp" "$body" | openssl dgst -sha256 -hmac "$signing_secret" -binary | od -An -tx1 | tr -d ' \n')
  curl -si "$ingest_url" -H 'Content-Type: application/json' \
    -H "X-Change-Timestamp: $timestamp" -H "X-Change-Signature: sha256=$signature" \
    --data-binary "$body"
}
send_change
```

Expect HTTP 202 and an event ID. Open the linked dashboard as the annotation reader, select payments/prod and include the receipt time. Follow the marker into the drawer. The raw view displays the original JSON and the reader has no replay control. A source writer can copy a replay command. In Explore, query Annotations by tag change. Open rule details and verify the same event is in the six-hour list.

## Acceptance runs

| Scenario | Action and expected observation |
| --- | --- |
| Timeline and enrichment | Seed a second service, a service-less event with restricted coverage and events on both sides of the selected range. Vary service/env, text and kind. Verify exclusion and stable pagination. Deliver a commit with a known PR/MR and verify message, author, revision, number/title and line totals on the dashboard. Make the provider unavailable and verify the marker survives. Exercise 21 references, warm-cache reads, distinct credential generations, self-managed origin with port, timeout and bounded redacted diagnostics. |
| Overlapping deployments | Repeat send_change, then substitute wave-2 for wave-1 and send again. Inspect two local silences, equality matchers, creator text, event link and renewed first expiry. Send deploy.finished for wave-1, let wave-2 expire. Repeat with deploy.failed. Unrelated alerts continue notifying. Check missing ID, empty matchers and default-off settings create only markers. |
| Disable vs. delete | Disable and resend, expect 410 and zero new effects. Delete and restore the disabled source, confirm it stays blocked. Enable and delete it, send a change before expiry, restore and verify UID, original connection and intervening history. Advance the test clock to purge and check ingest/restore rejection. |
| Authorities and retention | Exercise reader, writer, annotation-only and unauthorized accounts in owner/target orgs. Rotate signing secret, test old/new before and at 24 hours. Rotate Argo token and test immediate replacement. Expire/delete a local annotation and verify its event disappears from list/detail/raw/facets while another target retains its own copy. |
| Fan-out and HA | Grant 14 targets publish and silence rights, include a duplicate ID, then remove the creator account. Send one start and inspect exactly 15 markers and 15 silences, none in the control org. Revoke a target and verify it gets no further writes. Interrupt workers after side-effect creation but before acknowledgment, restart and verify exactly one local effect. |
| Admission | Send a signed unsupported type, malformed supported JSON, invalid credentials and a stale Generic timestamp. Verify the contract statuses and absence of enrichment, markers and silences. Exceed per-source quota from two replicas. No over-limit request creates partial fan-out. |
| Provisioning and Terraform | Apply the sample in the [declarative contract](contracts/provisioning.md), restart twice and verify one stable UID. Change enabled, then state to deleted and present. Against the compatible provider run terraform init, apply, import into fresh state, plan, destroy and reapply before expiry. Expect a clean post-import plan, recoverable deletion and retained credentials. |
| Capacity and adoption | Drive signed requests for at least five minutes at 50/s per instance across at least ten source UIDs with steady pacing under quota. Record client p99 and oldest pending age through the run, including provider delays and fan-out. Require p99 <150 ms and lag <5 s. Inspect bounded metrics, one redacted log per delivery, actor-attributed mutation audit and anonymous adoption counters. |
| Rollout | Exercise flag off/on and downgrade-compatible mixed deployments. Compare hand-built annotations before and after the migration-guide cutover. Verify a dashboard editor can add Changes manually and that new service-variable dashboards enable it once. |

## Run focused suites

Run the focused backend, frontend and browser checks with the preview enabled in the test instance.

```bash
go test ./pkg/services/changeevents/... ./pkg/services/provisioning/changesources/...
pnpm exec jest --no-watch --runTestsByPath public/app/features/dashboard-scene/scene/DashboardDataLayerSet.test.ts public/app/features/alerting/unified/components/silences/SilenceDetails.test.tsx
pnpm exec jest --no-watch public/app/features/change-events
pnpm exec playwright test --project=change-events
make test-go-integration-postgres
```

Run SQLite and MySQL coverage alongside PostgreSQL for admission atomicity, concurrent workers, uniqueness, quota limits and migration compatibility. Use the repository's Playwright runner for the three-role dashboard, admin and Explore journeys. Confirm SC-004 at GA using the denominators and equal reporting periods in [the plan](plan.md).

## Local validation on December 25, 2026

A local Grafana server on PostgreSQL accepted GitHub, GitLab, Argo and Generic webhooks and the source form's signed test. The server returned an event ID for each accepted delivery, rejected a stale edit with HTTP 412 and returned local timeline, detail, raw and replay responses. An authenticated request to the sources collection returned HTTP 404 with the preview disabled and HTTP 200 with it enabled. The two instances shared a database. A separate binary built from the unmodified parent commit started against the upgraded database. The previous binary read a projected change through the existing annotations API, and the current binary read a CI annotation created by the previous binary.

A real Alertmanager created a silence matching the service and environment, extended the same silence ID on a repeated start and expired it on finish. Tests also exercised reconciliation after an external write timed out.

The browser investigation exercised the dashboard as a Viewer, selected the service and inspected the original delivery. It repeated the investigation in Explore after granting the user the Editor role for Explore access. The same user opened the rule details page and found the deployment in its six-hour service timeline. The Viewer received HTTP 403 for destination discovery and grant creation/revocation. The owner could not select an unconsented destination. These automated checks do not provide the four human setup times or the incident-investigation time from the success criteria.

The capacity exercise sent 15,000 Generic deliveries in five minutes, using ten sources, the owner and fourteen authorized destination organizations, and a provider fixture with a 500 ms response delay. Each of the following runs accepted all 15,000 deliveries.

| Run | Acknowledgment p99 | Maximum sampled oldest pending age |
| --- | ---: | ---: |
| Initial projection worker | 1,310 ms | 288.1 s |
| Batched fan-out and parallel projection | 848 ms | 248.2 s |
| Concurrent annotation tag creation | 1,018 ms | 118.8 s |
| Batched tag resolution and atomic PostgreSQL claim | 575 ms | 66.0 s |
| Consolidated admission and 24 PostgreSQL projection workers | 805 ms | 24.3 s |

The final driver sampled lag on a separate thread to keep submissions at 50/s during sampling. All 225,000 organization-local projections eventually completed. Both measurements exceed the acceptance limits of 150 ms and 5 s.


Terraform initialized with Grafana provider v5.3.0. Provider validation rejected the proposed `grafana_change_source` resource type, so apply, import, clean plan, destroy and reapply could not run. The January, February and March rollout checkpoints and June GA adoption measurements require future deployments and participant data.
