# Validate Change Events

Run after implementation from the Grafana repository root. Use an isolated development database, Org Admin, Viewer and dashboard editor accounts, a destination administrator, test repositories and a Grafana-managed alert rule routed to a test contact point.

```sh
pnpm install --frozen-lockfile
GF_FEATURE_TOGGLES_ENABLE=changeEvents make run
# In another login shell
pnpm start
```

1. Sign in at localhost:3000. Under Administration → Change events create payments-ci, defaults service=payments and env=prod. Copy its URL and signing secret into the test tool's secret store. Follow each setup tab. Send the built-in test, a GitHub deployment, GitLab deployment, Argo sync and Generic change to the same URL. Check 202 and find each supported event ID and format in the drawer. For a reproducible Generic request, set CHANGE_URL and CHANGE_SECRET privately and run the following with Bash, OpenSSL and curl.

   ```bash
   body='{"kind":"config.change","message":"quickstart revision","labels":{"env":"stage"}}'
   ts=$(date +%s)
   sig=$(printf '%s.%s' "$ts" "$body" | openssl dgst -sha256 -hmac "$CHANGE_SECRET" -binary | od -An -v -tx1 | tr -d ' \n')
   curl -i "$CHANGE_URL" -H 'Content-Type: application/json' -H "X-Change-Timestamp: $ts" \
     -H "X-Change-Signature: sha256=$sig" --data-binary "$body"
   ```

2. Confirm stage overrides prod. Send an authenticated unsupported hook, malformed supported body, wrong signature and stale timestamp. Verify the [intake outcomes](contracts/intake.md) and no extra markers. In clock-controlled tests rotate twice and probe immediately before and at 24 hours. Replace the URL and verify the previous capability fails.
3. Create a dashboard with a service variable. Also link a folder containing an existing dashboard. As Viewer filter time, service, env, kind and message in the drawer. Compare results with Explore's change tag and rule detail's last six hours. Include service-less, out-of-coverage and other-org fixtures. Move the linked dashboard and confirm history remains searchable. As editor save/reload manual Changes selection in each dashboard schema.
4. Inspect a deployment with commit and PR/MR metadata. Check title, author, revision, diff counts and destination links. Simulate provider timeout, secret-bearing error and disabled enrichment. Verify readable original marker and safe diagnostics on failures. As Viewer inspect detail and export, then call raw and replay directly. Expect only safe fields and denied protected routes. As source manager inspect pretty JSON, copy replay, supply current credentials and verify byte-preserving submission follows intake rules.
5. Enable Quiet during deploys. Configure fourteen approved destinations, revoke the creator's membership and send starts for two IDs. Observe one native silence per deployment per approved org, exact label matching and linked event. Repeat one start, then fail it. Verify only that deadline changes and matching pages resume on failure or native expiry, subject to other silences. Missing ID/empty matchers yield markers only. Revoke one grant, simulate an unavailable destination and restart a worker mid-projection. Confirm other destinations retain one marker per event and their original deadlines.
6. Disable, delete, restore and retry through the API, UI, provisioned YAML and companion Terraform resource. Expect 410 while inactive, restored identity and prior enabled state, retained history and idempotent reconciliation. Advance a test clock beyond retention and verify purge. Check quota boundaries including zero unlimited sources and confirm the preview toggle hides/disables entry points.
7. Run the planned focused suites and database matrix. Use a non-watch Jest run.

   ```sh
   go test ./pkg/services/changeevents/...
   pnpm exec jest --no-watch --runTestsByPath public/app/features/change-events/ChangeEventsDrawer.test.tsx
   make devenv sources=postgres_tests,mysql_tests
   make test-go-integration-postgres
   make test-go-integration-mysql
   ```

8. Pace signed deliveries across at least six sources at a combined 50/s per instance for ten minutes. Record send-to-202 p99 below 150 ms and receipt-to-visibility lag below five seconds, including the last authorized copy. Count missing IDs, duplicate markers and unexpected throttles. Repeat with slow enrichment and inspect bounded metric series, single admission logs, actor audit trail and adoption interactions. Use isolated quota-saturation and destination-outage runs to verify rejection and recovery separately.
