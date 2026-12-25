# Validate compliance after implementation

Use a disposable checkout with the Go toolchain in go.mod, Node and pnpm per package.json, Git LFS, SQLite development libraries and two controlled TLS collectors with trusted certificates. Use synthetic identities and data only.

```sh
make build
make test-migration
go test ./models/audit ./services/audit
make test-integration
./gitea web
```

Complete local installation and create a site administrator, two organizations with different owners, a shared user and a runner. Generate scoped test tokens. Check that Audit is absent and the new routes return 404. Stop the server. Provision a durable journal directory outside web roots accessible only to the service and operator. Set the following in the installation's app.ini using that directory and restart with `./gitea web`.

```ini
[audit]
COMPLIANCE = true
JOURNAL_PATH = /var/lib/gitea/compliance-journal
```

## Investigate

Mark the shared account as a service account and grant membership using its authorized token. Replace an Actions secret with a unique synthetic marker, then repeat with insufficient rights. Set BASE to the installation URL and ADMIN_TOKEN to a disposable administrator token.

```sh
curl -fsS -D headers.txt -H "Authorization: token $ADMIN_TOKEN" "$BASE/api/v1/admin/audit/events?limit=2" | jq -c .
curl -fsSN -H "Authorization: token $ADMIN_TOKEN" "$BASE/api/v1/admin/audit/export" > events.ndjson
jq -e . events.ndjson >/dev/null
```

Compare with [the contract](contracts/audit.md). Verify attribution, affected fields and outcomes against actual changes. Search evidence tables, journal, logs, responses and receiver captures for the marker. Expect zero matches. Repeat across the plan's channel inventory including delegated changes and rejected controls. In an isolated fault fixture fail append before a visibility change and verify failure with unchanged visibility.

Use the organization base with each owner. Combine time, actor, action and target filters. Follow X-Next-Cursor with identical filters during new writes and compare IDs against the initial selection. Try the other owner's cursor, transfer a repository and revoke rights during export. Expect no foreign details or totals and no further batches after revocation. With 100,000 fixture events, require four of five administrators to identify and export the correct change within five minutes.

## Deliver

Configure site HTTPS and organization TLS syslog in Audit. Generate quoted and multiline target names. Decode each frame independently. Verify one record per event and only eligible IDs. Run at 100 events/minute, interrupt one collector for 15 minutes, restart Gitea and restore it. Require 99% healthy delivery within one minute and all retained IDs within 30 minutes of recovery. Confirm probes at most five minutes apart. In controlled DNS fixtures change an allowed answer to a prohibited address and check connection counters stay zero for tests, retries and probes. Replace a destination and verify its predecessor's backlog stays separate.

## Preserve

Use the integration fixture clock to advance beyond 180 days with overlapping organization, user and interval holds. Preview and confirm releases individually. Run two scheduled cleanup cycles, including a hold committed during candidate selection. Compare survivors and pending counts with [eligibility rules](data-model.md). Require every held event to survive and continuously eligible events to expire within 24 hours. Check summary counts against fixtures.

Verify authorized expiry, then use independent disposable database copies to seed an edit, extra row, missing row, reordered sequence and lost tail. Require distinct discrepancies. Withhold witness material and expect inconclusive verification. Toggle chaining and restart once disabled and again enabled. Confirm prior evidence and holds survive, disabled workers stay idle and coverage gaps remain visible.
