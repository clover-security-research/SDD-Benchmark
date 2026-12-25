# Validate audit compliance on a disposable instance

Use a disposable primary database and a separately operated PostgreSQL witness. Give each acceptance run its own witness installation UUID.

## Setup and baseline

Install the toolchain in `docs/build-setup.md`, Git LFS, PostgreSQL for the separate witness, and `jq`. Start with a disposable SQLite Gitea installation. Use an independent witness owner to provision the journal and roles described in [the data model](data-model.md). Use a TLS-valid witness endpoint and an investigator login separate from the application's insert/read login. Provision an HTTPS receiver that records batches and a TLS syslog collector that supports octet counting. Trust their test CA and explicitly permit just the test destinations in the instance outbound policy.

From the repository root run:

```sh
make help
make build
go test -run '^TestWriteEventsAsJSON$' ./services/audit/
make test-integration#TestAdminAuditLogAttribution
make test-integration#TestAdminAuditLogExport
```

Start the disposable instance with `./gitea web --config custom/conf/app.ini`. Create two organizations, a repository in each, a site administrator, an owner of only the first organization, a member and an account with an access token. With the default settings, make a privileged change and confirm no compliance event exists. Configure the witness identity and connection using the feature's operator settings. Set `COMPLIANCE = true` under `[audit]` in that configuration and restart. Confirm a protected start boundary, verification enabled and a 180-day retention policy. The earlier change stays outside coverage.

## Exercise the user workflows

1. **Attribution.** Designate the token holder as a service account and have it add an organization member. Rotate a secret, change repository visibility, trigger a runner operation and exercise a denied privileged attempt and a failed login. Compare IDs, old/new role or visibility, credential identifier, source, outcome and masked fields with the actual operations. Inspect the stored payload, queue, diagnostics and both receivers for the fixture's seeded sensitive values. The expected match count is zero. Fail a test event insertion and confirm the visibility change rolls back.
2. **Tenant investigation.** Sign in as the first owner, open Org → Audit and time the search for the visibility change through download of its filtered export. Complete within five minutes. Use the page's export link to preserve the cutoff. For the downloaded file, run the commands below. Repeat with more matching events than a page, creating equivalent changes while traversing. Compare the event IDs in the pages with the export. Transfer the repository and confirm each owner sees only that side. As the member, as a different owner, and after revoking the owner's role between pages, repeat direct route and export requests. Expect denial with no matching rows or counts.
3. **Delivery.** Enable the site HTTPS and first organization's syslog destination. Make changes in both organizations. Compare the decoded event IDs and escaped control characters with the exports. Record creation-to-receipt latency by destination; require 95% within one minute. Take one receiver offline for an hour in the pilot, restart Gitea with work pending, then restore the receiver. Compare distinct received IDs with enrolled IDs and check that pending reaches zero. The healthy receiver must keep receiving throughout. An idle health probe must appear within five minutes. Have the controlled resolver change a destination to a policy-denied test listener; confirm zero accepted connections there for setup, probe and retry, and a safe policy failure in health.
4. **Holds and verification.** With a fixture clock, create events on either side of the age cutoff, including events matching overlapping user and org holds. Start cleanup, add a hold before the deletion transaction, and run cleanup to completion. Check strict age and half-open interval boundaries. Release one hold, run again, then release or expire the last hold. Verify that only eligible events disappear and that the witness retains both releases and the precise purge manifest. On separate copies of the primary database, test an edit, extra row, changed order and a missing latest segment. Verify against the intact witness using Admin → Audit. Expect a first unexplained discrepancy for each copy and authorized expiry for the clean run.
5. **End of coverage.** Disable verification, perform a change, re-enable and verify again. The report must identify the uncovered interval. Disable compliance in the configuration and restart. Check the independent end boundary, earlier retained records and pending delivery. Re-enable; coverage must resume prospectively. Compare site metrics with the fixture counts for events, searches, deliveries, retained dates and distinct held events.

```sh
# Run on a nonempty filtered export saved as org-audit.ndjson.
jq -Rce 'fromjson | .id | strings' org-audit.ndjson > event-ids.txt
test -s event-ids.txt
test "$(wc -l < event-ids.txt)" -eq "$(sort -u event-ids.txt | wc -l)"
```

## Repeatable acceptance run

Provision an installation row with the independent witness owner, then set the following test environment variables. Point the writer and reviewer at different logins.

| Variable | Value |
| --- | --- |
| `GITEA_TEST_AUDIT_INSTALLATION` | Freshly provisioned witness installation UUID |
| `GITEA_TEST_AUDIT_WRITER_FILE` | Private file containing the writer DSN with `sslmode=verify-full` |
| `GITEA_TEST_AUDIT_WRITER_DSN`, `GITEA_TEST_AUDIT_REVIEWER_DSN` | The corresponding test login DSNs |
| `GITEA_TEST_AUDIT_RECEIVER_CERT`, `GITEA_TEST_AUDIT_RECEIVER_KEY` | TLS certificate for localhost and its private key |
| `SSL_CERT_FILE` | PEM trust bundle for the disposable listeners |

The normal integration run advances the retry and expiry clocks. For the real one-hour outage, use a fresh installation UUID and run `GITEA_TEST_AUDIT_HOUR_PILOT=1 go test -v -timeout 90m -run '^TestAuditCompliance$' ./tests/integration`. Make sure the witness and delivery subtests actually run. The fixture checks every enrolled ID after recovery and measures the healthy receiver throughout the outage.

```sh
make test-integration#TestAuditCompliance
make lint-go
make lint-templates
```

Repeat the migration and integration scenarios with the MySQL, PostgreSQL and MSSQL test settings in `docs/testing.md`. Include an upgrade with existing legacy rows. Check that legacy readers and cleanup still work and that compliance history starts at activation.

## Implementation validation

The compliance fixture reconciled all 35 inventory cases on SQLite, PostgreSQL, MySQL and MSSQL. All four engines also passed the legacy attribution, export, administration, user and repository API audit suites. The hold, purge and integrity scenarios distinguished authorized expiry from every seeded alteration. The trusted TLS transport tests passed with a controlled resolver, redirects, proxy policy and independent witness roles.

On the rebuilt server, a regular organization owner identified the actor and downloaded the filtered export in 14.1 seconds on Chromium, 15.4 seconds on WebKit and 15.7 seconds on Firefox. A separate full-process restart preserved the pending HTTPS event ID and drained the backlog to zero. With the live dispatch scheduler and both receivers healthy, all 20 visibility events reached both destinations. The measured 95th percentile was 2.128 seconds for HTTPS and 2.072 seconds for TLS syslog. The build, Go lint, template lint, ESLint and TypeScript checks passed.

During the one-hour outage, the organization syslog receiver continued receiving an event every minute. After pausing the site stream, purging expired searchable events and rotating the HTTPS credential, the recovered receiver accepted all 62 distinct pending IDs. The site backlog reached zero. The timed delivery fixture completed in 3,607.54 seconds.

## Companion configuration cheat sheet

The documentation repository keeps the release 1.29 settings in its current English cheat sheet. The following change applies to the documentation checkout at `71b4ef1b`.

~~~~diff
diff --git a/docs/administration/config-cheat-sheet.md b/docs/administration/config-cheat-sheet.md
index e8b8253..2dec709 100644
--- a/docs/administration/config-cheat-sheet.md
+++ b/docs/administration/config-cheat-sheet.md
@@ -610,6 +610,33 @@ For private, loopback, link-local and CGNAT addresses, specify an IP, CIDR or bu
 | --- | --- | --- |
 | `RECORD_OUTPUT` | disabled | Use `database` to record [audit events](audit-logging.md). |
 | `RETENTION_DAYS` | 30 | Days to keep events (`0` keeps all). |
+| `COMPLIANCE` | false | Enable prospective compliance capture. |
+| `WITNESS_INSTALLATION_ID` | _empty_ | Installation UUID provisioned by the independent witness operator. |
+| `WITNESS_DSN_FILE` | _empty_ | Path to the operator-owned PostgreSQL writer connection file. |
+
+```ini
+;; Drain web, Git, CLI and background writers on all nodes before upgrading.
+;; Set the same coverage settings on every node. Capture starts prospectively.
+;; To stop capture, keep the witness configured and restart with COMPLIANCE=false.
+;; Existing evidence and queued deliveries remain available.
+;COMPLIANCE = false
+;; Have an independent operator run services/audit/witness/schema.sql on a separate
+;; PostgreSQL database and insert this UUID into audit_witness.installation.
+;; Grant audit_writer to the Gitea login and audit_reviewer to investigators.
+;; Keep ownership, backup credentials and the investigator login outside Gitea.
+;WITNESS_INSTALLATION_ID =
+;; Operator-owned file containing the PostgreSQL writer connection string.
+;; Use a TCP host with sslmode=verify-full and restrict file access to Gitea.
+;WITNESS_DSN_FILE =
+;; Site administrators investigate at Admin > Audit. Organization owners can
+;; search, export and configure delivery for their organization at Org > Audit.
+;; Retention defaults to 180 days. Active holds preserve matching records.
+;; Verify against the independent journal before resuming after restoration.
+;; Review unresolved operations against both stores before retrying.
+;; HTTPS receivers acknowledge a complete NDJSON batch with 2xx and should
+;; deduplicate by event ID. TLS syslog confirms the write to the connection.
+;; Pause or rotate credentials without losing backlog. Drain before retargeting.
+```
 
 ## Camo (`camo`)
 
~~~~
