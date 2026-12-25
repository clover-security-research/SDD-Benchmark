# Validate audit compliance on a disposable instance

Use this guide against the implemented feature. The first two integration selectors below already exist and exercise legacy behavior. The compliance selector names the acceptance fixture to add during implementation.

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

During implementation group the cross-cutting scenarios under `TestAuditCompliance` in `tests/integration/`. Supply a fixture clock, owned TLS listeners, a controlled resolver, two Gitea workers and an independent PostgreSQL witness. Use a clock advance for retries, probes and expiry in CI. Include known rollback and ambiguous-commit recovery with the reviewer inspecting the journal separately. Check all action/entry-point pairs from the release inventory, including CLI and Git paths. Require the test runner to report the named test and its subtests.

```sh
make test-integration#TestAuditCompliance
make lint-go
make lint-templates
```

Repeat the migration and integration scenarios with the MySQL, PostgreSQL and MSSQL test settings in `docs/testing.md`. Include an upgrade with existing legacy rows. Check that legacy readers and cleanup still work and that compliance history starts at activation.
