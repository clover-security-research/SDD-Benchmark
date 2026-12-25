# Change Events validation

Run after implementation from the repository root with toolchains in [plan](plan.md), local SQLite, an org admin, delegated reader/writer accounts and a test notification receiver. Use disposable orgs and credentials. Start backend and frontend in separate terminals.

~~~sh
pnpm install --frozen-lockfile
GF_FEATURE_TOGGLES_ENABLE=changeEvents make run
~~~

~~~sh
pnpm start
~~~

Open http://localhost:3000 and create payments-ci under Administration → Change events with GitHub defaults, service=payments and env=prod. Copy its private URL and signing secret. Send test event and confirm a custom marker. In Bash with OpenSSL and curl, use disposable credentials on a private machine.

~~~bash
read -rs -p 'Private URL ' url
read -rs -p 'Signing secret ' secret
body='{"kind":"deploy.started","message":"payments v2","deploymentId":"42"}'
send_change() {
  ts=$(date +%s)
  sig=$(printf '%s.%s' "$ts" "$body" | openssl dgst -sha256 -hmac "$secret" -hex | awk '{print $NF}')
  curl -i -H 'Content-Type: application/json' -H "X-Change-Timestamp: $ts" -H "X-Change-Signature: sha256=$sig" --data-binary "$body" "$url"
}
send_change
~~~

Expect 202 and tracking ID. Verify Generic detection and merged labels in history. Use the [contract](contracts/api.md) and [state transitions](data-model.md) for these checks.

1. Enable Changes on two payments dashboards. Compare prod and staging, a service-wide marker, Explore change tag search and the alert six-hour panel. Send native default-branch push, release, GitLab deployment and Argo sync fixtures. Verify titles, authors, diff counts and review links with a known repository. Delay provider beyond ten seconds and verify prompt visibility and sanitized diagnostics.
2. Compare annotation-only, source reader and combined reader/writer access to details, raw and replay. Run copied curl and verify a new ID. Check logs and analytics for protected values. Exercise bad signature, malformed signed payload, unsupported action and quota overflow. Expect 401, 400, ignored 202 and 429 with no publication.
3. Enable 15-minute quiet mode and call send_change again with a fresh deployment ID. Repeat at minute ten. Verify one silence until minute 25 and unrelated notifications continue. Change body kind to deploy.failed and resend. Confirm immediate closure and next eligible notification. Repeat for success and natural expiry.
4. Grant fourteen additional orgs publication, vary silence grants and exclude a fifteenth. Remove creator, deliver and verify fifteen unique copies. Interrupt one destination and restart workers during publication. Verify recovery without duplicates or stale silence. Revoke one grant and check next delivery. Disable then delete and expect 410 across all targets. Restore and verify still disabled.
5. Exercise API, provisioning reload and Terraform reapply against equivalent settings. Verify audit attribution. Use fake time for rotation at 24h minus 1ms and exactly 24h, deletion at 30 days, repeated rotations and cache expiry. Restart with toggle disabled and verify hidden controls and blocked ingestion.

~~~sh
go test ./pkg/services/changeevents/... ./pkg/services/annotations/annotationsimpl ./pkg/services/ngalert/notifier
pnpm exec jest --no-watch --runInBand public/app/features/changeEvents
make devenv sources=postgres_tests,mysql_tests
make test-go-integration-postgres
~~~

Run TestIntegration cases on MySQL too. Include concurrency, lease recovery, grant revocation and rollback tests. Run Playwright across management and investigation flows. Load test with ten independent sources at five signed requests/s each for ten minutes per instance. Measure p99 acknowledgement below 150 ms and every marker visible within five seconds while enrichment stalls.

Record SC-001 and SC-003 with five teams and five responders respectively, requiring four independent successes in each exercise and two minutes for incident identification. Require zero missed or unrelated suppressions and exact SC-005 copy counts. At GA compare reporting instances with sources (≥25%), drawer use in tracked incidents (≥30%) and deploy-marker ticket counts in equal 90-day periods ending at preview and GA (≥50% reduction).
