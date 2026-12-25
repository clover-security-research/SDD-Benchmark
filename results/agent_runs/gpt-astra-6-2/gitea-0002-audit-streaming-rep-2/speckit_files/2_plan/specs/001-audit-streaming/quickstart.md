# Validate audit compliance after implementation

Use a disposable checkout and database. Install the Go toolchain declared in `go.mod`, the Node and pnpm versions from `package.json`, Make, Git LFS, curl and jq. Use the SQLite default for a first pass. Repeat concurrent append/cleanup and upgrade scenarios on the other supported databases using the settings in `docs/testing.md`.

```sh
make help
make build
go test -run '^TestWriteEventsAsJSON$' ./services/audit/
make test-integration#TestAdminAuditLogExport
./gitea web --config custom/conf/app.ini
```

Complete the local installer. Start once with legacy database recording and compliance off. Generate an ordinary audit event and save the existing view/export as a baseline. Provision two distinct site administrators, two organizations with separate owners, private repositories, a service account with a scoped token, and a runner. Configure independently administered test services implementing the [witness](contracts/witness.md) and [receiver](contracts/streaming.md) contracts, including trusted TLS and the minimum instance egress allow entries. Give the reviewer separate witness read credentials. Enable the proposed setting in the existing audit section and restart all nodes on the new binary.

```ini
[audit]
COMPLIANCE = true
```

Confirm Admin → Audit displays a start time and chained coverage. The pre-existing event should retain its original provenance. Configure one site HTTPS destination and one organization TLS syslog destination with receipts. Keep the second organization as the isolation control.

## Exercise the investigation

Make a private repository public with the service account token. Record the repository ID and operation time. In Org → Audit, an owner should identify the actual actor, credential ID and old/new visibility, then export the evidence in under five minutes. Repeat with impersonation, an anonymous authentication failure, a denied operation and an internal job. Perform a cross-org transfer and compare both organization views with the site view. Revoke an owner's role between two page requests and verify that reuse of their continuation or export snapshot yields no records or totals.

The following commands exercise the [management contract](contracts/management.md) against the first organization. Set `GITEA_URL`, `ORG`, `ORG_TOKEN` and `REPO_ID` for the disposable instance. Seed 10,000 matching events in the integration fixture for the large-export run. Scope by target to exclude observation of the audit API itself.

```sh
base="$GITEA_URL/api/v1/orgs/$ORG/audit"
auth="Authorization: token $ORG_TOKEN"
curl -fsSG -H "$auth" "$base/events" --data "target_type=repository" --data "target_id=$REPO_ID" --data 'limit=1' > page.json
snapshot=$(jq -er .snapshot page.json)
curl -fsSG -D export.headers -H "$auth" "$base/export" --data "target_type=repository" --data "target_id=$REPO_ID" --data-urlencode "snapshot=$snapshot" > events.ndjson
jq -r .event_id events.ndjson | sort | uniq -d
wc -l events.ndjson
```

Expect no duplicate IDs and 10,000 lines for the seeded run. Follow every next cursor with the same filters while another client appends matching events. Compare the sorted page IDs against the export and the fixture ledger. Issue an org request with a conflicting scope and confirm 403 without a total. Test that new arrivals appear on a fresh search.

## Acceptance exercises

| Exercise | Expected observation |
| --- | --- |
| Reconcile known operations across auth, repository, org, package, Actions and site admin entry points. Include every supported actor type, background work and rejected attempts. Interrupt the database writer and witness separately during a visibility change. | Every known operation has attributable evidence. An unavailable recording path prevents the change, emits a safe operator signal and leaves visibility unchanged. An export recording failure sends no evidence bytes. |
| Put distinct disposable canaries in sensitive fields, nested and unknown inputs, labels, URLs and old values. Include CR/LF and quotes. Check stored rows, outbox, SQL/application diagnostics, HTML, both receiver captures and NDJSON. | Zero canaries in any audit copy. Baseline and mixed-case custom sensitive keys are masked. Each delivered record parses exactly once with the server-assigned source and severity. |
| Compare both receivers' IDs and timestamps to scope projections. Interrupt one for ten minutes, produce events, prune eligible local records and restart Gitea. Restore it and simulate a lost acknowledgment. | Healthy p95 arrival at most 60 seconds. Independent healthy stream continues. Every pending ID arrives after restart with duplicates identifiable. Probe and backlog distinguish idle, failed and recovered. |
| In an isolated integration fixture, deny the receiver IP after setup and vary DNS answers on subsequent attempts. Count connections at the denied listener, including redirects and receipt requests. | Zero prohibited connections during setup, probe, batch or retry. An authorized admin sees the failure class. |
| Seed before, exactly at and after a frozen cutoff. Apply overlapping org/user/time holds, accept one between cleanup batches, request retention reduction and release. Approve using another site admin. Run the scheduled cleanup from site task administration. Repeat with age zero. | Self-approval fails. Protected and boundary records survive. The next completed cleanup removes every eligible unheld event. Zero preserves all. A later hold reports missing coverage for already expired records. |
| Use separate disposable copies of a verified dataset. Seed an altered value, insertion, missing interior row, reordered sequence and truncated tail. Verify each against the original independent witness. Compare with approved cleanup, an unchained interval and a witness outage. | Distinct discrepancy categories, exact authorized expiry, explicit unverified intervals and an incomplete verification on outage. A clean survivor verifies. |
| Upgrade a legacy fixture with explicit retention and repeat existing view/export tests with compliance off. Restart with a changed config during active coverage. | Original behavior and settings survive upgrade. No historical coverage is fabricated. An unapproved protection reduction cannot take effect on restart. |

Use fixture clocks and deterministic worker completion for automated coverage. The ten-minute outage and timed investigation are release exercises. After implementing the feature, run `make fmt`, `make generate-swagger`, `make lint-go`, `make lint-templates` and the relevant integration and migration tests. Run frontend lint for any changed frontend sources. Commands that cover existing behavior establish a baseline; the acceptance exercises require the planned implementation.
