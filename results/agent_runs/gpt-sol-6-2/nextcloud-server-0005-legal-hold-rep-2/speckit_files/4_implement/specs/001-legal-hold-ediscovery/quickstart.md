<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Live validation guide

Run after implementation on a disposable Nextcloud 36 instance with PHP 8.3 or a supported newer version, SQLite or PostgreSQL, HTTPS, cron, a mail sink and controlled WebDAV, S3-compatible and Relativity test services. Run commands from the checkout as the web-server user where applicable. Provision an admin, two delegated managers, one guest member and two custodians, including a disabled account. Install and seed Calendar and Contacts support. Run browser actions in separate sessions.

```sh
php occ app:enable admin_audit
php occ app:enable ediscovery
php occ background:cron
php cron.php
php occ ediscovery:cases
php occ ediscovery:held-accounts
```

Use the [contracts](contracts/interfaces.md) for endpoint inputs and state names. Run the worker regularly during asynchronous checks and use controlled test time or short configured intervals for reminder, expiry and backoff scenarios.

| Scenario | Steps and expected outcomes |
|---|---|
| Case roles | Create a case as one manager and add the guest. Compare case lists and direct case, evidence and export URLs as the other manager, guest and admin. Verify membership changes are denied to the guest. Remove the guest and replay their URLs. Transfer ownership to the other manager and confirm the new owner's lifecycle permissions. |
| Immediate preservation | Seed known files and hash them with `sha256sum`. Keep a Files session open before placing a hold. Immediately overwrite, delete a subtree and delete through a share as a different user. Empty trash, run automatic expiry, and compare recoverable evidence hashes with the originals. Repeat with a controlled preservation write failure and check source bytes survive. Test concurrent placement versus finalization and cleanup, including object-backed and encrypted home storage fixtures. |
| Overlap and notices | Place notified and silent holds across two cases on one custodian, plus a hold on the disabled custodian. Verify the notified placement initiates mail and in-app delivery within one minute and starts the 14-day cadence. Acknowledge as the recipient and confirm the new 90-day cadence. Switch modes and verify dismissal, stale job cancellation and a fresh cycle. Release one of the overlapping cases and confirm expiry stays paused. Release the final hold, run expiry and nightly cleanup, and verify the copies disappear. Add a fresh hold before cleanup in a second run and verify the copies survive. |
| Search and review | Seed at least 3,214 matching items and a known truncated or unavailable custodian/source pair. Check the available result count, grouping and coverage reasons. Change one file and delete another under hold, remove the result set and reopen both saved references. Verify live metadata and preserved bytes respectively, and verify tags remain independent across cases. |
| Export | Test filtered results, selected rows and 50,000 valid pasted references. Include colliding paths. Download a ready ZIP, run `unzip -t evidence.zip`, and verify every load-file archive path and SHA-256 against its extracted file. Check reference round trips and the case log snapshot. Try unavailable and outside-case references and confirm no partial package is published. |
| Delivery | Approve test-only service scopes as admin and deliver through each adapter. Verify status and sanitized response bounds. Configure one transient failure followed by success. Confirm retries stop on expiry, closure and revocation. Have a test service return a redirect and verify its target receives no request or credentials. |
| Closure and audit | Close a populated case and check read-only records and downloads of unexpired exports, including logged downloads. After export expiry, verify denial and cleanup. Explicitly delete the closed case and verify its administrative deletion record survives. Compare both logs against the required events and confirm telemetry uses aggregate counts only after opt-in. |
| Usability | Ask five representative legal-team testers, including a guest, to complete the actions authorized for their roles. Verify at least four complete their workflow without admin intervention after provisioning. |

Run focused suites and build checks from the repository root.

```sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/ediscovery/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/ediscovery/tests
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/Files
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_trashbin/tests
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_versions/tests
npm run build
bash build/autoloaderchecker.sh
bash build/openapi-checker.sh
```

## Implementation validation record

Validation used a disposable Nextcloud 36 instance with PHP 8.3.37, SQLite, controlled HTTPS receivers, and a local SMTP sink. The repository tests also ran against PostgreSQL. The HTTPS Relativity fixture implemented the configured OAuth token service and authenticated ZIP receiver.

| Outcome | Observed result |
|---|---|
| SC-001 | Verified SHA-256 and bytes for local and encrypted home pre-images. A live shared write and delete, DAV chunk completion, and explicit trash removal preserved the sampled bytes. Focused tests covered an already-open stream, failed capture rollback, object-backed storage, and the expiry gates. |
| SC-002 | Two live cases held the same account. Cleanup retained the copies after the first release and after placement of a new hold before cleanup. The first forced nightly job after final release removed the copies. |
| SC-003 | A live notified hold reached the SMTP sink and the Notifications app in under one minute. Only the recipient could acknowledge it. Tests exercised mode changes, acknowledgement scheduling, and silent holds without notice cycles. |
| SC-004 | Live discovery found natives from Files, CalDAV and CardDAV and reopened them after result deletion. A seeded provider test paged 3,214 matches, replayed a page without duplicate rows, and recorded unavailable and truncated coverage. |
| SC-005 | The 50,000-reference fixture produced 50,000 natives and both CSV files. Packaging verified every native hash. The test reopened a reference independently of result rows. Live ZIP downloads were also checked byte-for-byte and through the delivery fixtures. |
| SC-006 | Live OCS calls denied unrelated managers, revoked members, unauthorized administrative actions, and deliveries against revoked approvals. Audit validation observed a case deletion event after its case-local records were removed. Tests covered immutable case logs, system actors, bounded diagnostics, and exclusion of private text and credentials. |
| SC-007 | Automated guest and delegated-manager sessions exercised custody, membership and ownership changes alongside the evidence and production workflows. The five-person legal-team acceptance exercise remains pending. |

The ZIP load file and case log use UTF-8 CSV and UTC timestamps. Text fields that could be interpreted as spreadsheet formulas are prefixed with an apostrophe.
