# Validation after implementation

Use a disposable checkout with pinned Go, Node and pnpm, SQLite, Grafana Alertmanager, curl, jq and OpenSSL. Prepare an Org Admin, viewer, delegated reader and writer, and two additional orgs. Enable changeEvents in both server and client through server settings.

```bash
pnpm install --frozen-lockfile
GF_FEATURE_TOGGLES_ENABLE=changeEvents make run
# Separate terminal
pnpm start
```

At localhost:3000 open Administration → Change events. Save payments-ci using the [example settings](contracts/http.md), copy the private address and signing secret, then Send test event. Confirm a 202 and a payments/prod annotation. Use only disposable credentials in this local shell.

```bash
read -rsp 'Delivery URL ' url
read -rsp 'Signing secret ' secret
send_change() {
  body=$(printf '{"kind":"%s","message":"wave 1","deploymentId":"d1"}' "$1")
  ts=$(date +%s)
  sig=$(printf '%s.%s' "$ts" "$body" | openssl dgst -sha256 -hmac "$secret" -hex | awk '{print $NF}')
  curl -i -H 'Content-Type: application/json' -H "X-Change-Timestamp: $ts" -H "X-Change-Signature: sha256=$sig" --data-binary "$body" "$url"
}
send_change deploy.started
```

1. Confirm no silence by default. Enable quieting and run the start twice, then `send_change deploy.finished`. Check one extended silence, exact comment, event link and immediate expiry. Repeat with failure and with timeout. Verify unrelated alerts still notify.
2. Deliver native default-branch GitHub push and Argo running fixtures to that URL using the contract. Verify distinct formats and shared defaults. Test unsupported signed events, invalid signatures, stale timestamps and malformed JSON against the status table. Confirm no side effects.
3. Add a source without service and a staging source. Check a prod payments dashboard as viewer, vary time and service, search change in Explore and inspect six hours on a payments alert rule. Compare raw JSON including large integers. Verify hover context, sanitized provider failure, viewer replay denial and writer replay.
4. Approve posting and quieting in one additional organization and leave another unapproved. Remove creator membership after attachment. Verify independent copies and silence IDs, then remove destination and check new work stops. Exercise deletion while active, restore, disable and delete again. Expect 410 while disabled. Use controlled clocks for rotation and retention boundaries in [the model](data-model.md).
5. Reconcile equivalent file and Terraform sources twice following the contract. Verify stable IDs, scoped grants and recovery. Disable the flag and verify existing manual annotations still work and new feature routes are unavailable.

Run from repository root after implementation.

```bash
go test ./pkg/services/changeevents/... ./pkg/services/annotations/... ./pkg/services/ngalert/notifier
pnpm exec jest --no-watch --runInBand public/app/features/changeEvents
make devenv sources=postgres_tests,mysql_tests
make test-go-integration-postgres
```

Run the corresponding MySQL integration suite in CI. For load validation distribute 50 signed requests/second per instance across at least ten sources for ten minutes with delayed repository responses. Record request-to-202 p99 below 150 ms and poll authorized event IDs for visibility within five seconds. Repeat with 14 approved destinations, matching and unrelated alert probes, a worker restart and one temporarily unavailable destination. Compare unique copies and windows against accepted IDs after recovery.
