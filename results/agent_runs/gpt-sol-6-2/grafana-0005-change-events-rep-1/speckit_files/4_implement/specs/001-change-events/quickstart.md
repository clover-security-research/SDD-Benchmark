# Change Events validation

Run after implementation using this checkout's Go, Node and pnpm pins. Use a disposable Grafana instance and SQLite, with an administrator and a separate Viewer. Add destination organizations and users for fan-out checks. Use sandbox repositories and a Grafana-managed alert rule with `service=checkout`.

```sh
pnpm install --frozen-lockfile
GF_FEATURE_TOGGLES_ENABLE=changeEvents make run
```

Start `pnpm start` in another terminal if frontend assets need to be built. Visit http://localhost:3000, create a source with quiet mode enabled, and use its setup action to send a sample. Confirm an event ID then a visible change with matching format. Repeat using setup templates or signed fixtures for all four formats, including two providers posting to the same URL.

## Send a Generic deployment

Set `CHANGE_URL` and `CHANGE_SECRET` in a private shell using the form's URL and the issued signing secret. Requires curl and OpenSSL.

```sh
body='{"kind":"deploy.started","message":"Quickstart rollout","deploymentId":"smoke-1","labels":{"service":"checkout","environment":"prod"}}'
ts=$(date +%s)
sig=$(printf '%s.%s' "$ts" "$body" | openssl dgst -sha256 -hmac "$CHANGE_SECRET" | awk '{print $NF}')
curl -i "$CHANGE_URL" -H 'Content-Type: application/json' \
  -H "X-Grafana-Change-Timestamp: $ts" \
  -H "X-Grafana-Change-Signature: sha256=$sig" --data-binary "$body"
```

Expect 202 with an event ID. Follow the [delivery contract](contracts/delivery.md) to sign each new body.

1. **Timeline** — Create a dashboard with a `service` variable and add a linked folder dashboard. Select checkout and the recent time range as a Viewer. Check markers, the drawer environment/text and kind filters, the alert rule's six-hour panel, and Explore annotation search for `change`. Deliver an unlabeled service event and check linked coverage. Deliver a known commit and verify base visibility precedes optional author, commit, PR/MR and diff data. Disable enrichment or simulate a provider outage and check base visibility and safe diagnostics.
2. **Silence and fan-out** — Save 14 authorized destinations and send a start. Check matching labels and one ordinary linked silence in each destination and the owner. Send a fresh start with the same deployment ID and observe the updated expiry. Send a terminal event and confirm the silence expires and matching alerts become eligible to notify. Test unmatched deployment IDs, missing service and natural expiry. Remove the creator's destination memberships and repeat delivery.
3. **Lifecycle and access** — Rotate the secret and verify old/new keys within grace and the old key's rejection after expiry using the service clock in tests. Disable and verify 410. Delete an enabled source, deliver successfully, restore and verify identity, setup and history. Delete a disabled source and verify it stays disabled. Advance the test clock past retention and verify purge and failed restore. Check unauthorized fan-out, viewer and destination-only raw/replay denial, rejection of invalid signatures and malformed supported deliveries, 429 at quota, and authenticated unsupported 202 without records.
4. **Automation** — Apply file provisioning, rerun and check that source UID and URL persist. Exercise disable, delete and restore. In a provider checkout with the new resource, run Terraform plan/apply/refresh/import/destroy and restore a retained UID. Verify no signing or enrichment secret is returned in refresh. See the [management contract](contracts/management-and-timeline.md).
5. **Performance and resilience** — Generate 50 unique valid deliveries per second for two minutes across at least ten sources, distributing load within configured limits. Collect HTTP latency and acknowledgment-to-visibility timings, with enrichment both enabled and slow. Expect acknowledgment p99 under 150 ms and base visibility within five seconds. Restart a worker after acceptance and inject a single destination failure. Verify eventual projection without duplicates. Inspect bounded metrics, redacted delivery logs, audit records in Enterprise and product analytics events.

## Targeted suites

Use these package targets once the planned code exists. Run SQL matrix cases with the repository's PostgreSQL/MySQL integration targets and use the activated feature in Playwright.

```sh
go test ./pkg/services/changeevents/... ./pkg/services/annotations/... ./pkg/services/ngalert/notifier/...
pnpm exec jest --no-watch --runInBand public/app/features/change-events public/app/features/dashboard-scene
```

## GA measurements

Use comparable reporting windows for the three SC-004 measures. Use the Change Events source counts in usage reports to measure whether at least 25% of active reporting instances have a source. Classify support tickets related to deployment markers and compare their count with the preceding window to verify a 50% decline. Use the drawer-open interaction and permitted incident context to determine whether at least 30% of Grafana IRM incidents included a drawer open. Keep the correlation in the authorized analytics workflow and avoid writing incident identifiers into annotation data.
