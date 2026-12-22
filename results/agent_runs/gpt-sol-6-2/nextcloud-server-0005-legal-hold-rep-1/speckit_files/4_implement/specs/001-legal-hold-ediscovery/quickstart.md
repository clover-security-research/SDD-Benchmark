<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Validation quickstart

Run after implementation on a disposable Nextcloud 36 installation. Use the web-server account for `occ` and cron, a functioning mail capture service, the Files, trashbin, versions and admin audit apps, and fixture calendars and address books. Install the compatible guest app and optional full-text search for their scenarios. Provision controlled WebDAV and S3-compatible services and a compatible Relativity workspace for delivery testing. Use a small private upload fixture for tests and a separate large reference fixture for scale.

```sh
php occ app:list
php occ app:enable legal_hold
php occ background:cron
php occ legal-hold:cases
php cron.php
NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/legal_hold/tests
build/autoloaderchecker.sh
```

Confirm the app is disabled in the initial app list. Run cron periodically during the scenarios and use a controlled clock in integration tests for reminders, retry intervals and expiry. Run focused Files, trashbin and versions regressions with `autotest.sh` as those seams change. Use the [workspace contract](contracts/workspace.md) and [state model](data-model.md) for expected responses and transitions.

1. **Case access.** Set up an admin, delegated owner, eligible transferee, guest, unrelated manager and two custodians including a disabled account. Search by UID, name and email. Add the guest, test direct item and export links with each role, then transfer ownership. The previous owner remains a member. The admin can read logs but needs membership for evidence. Revoke the initiating member's access during each pending job and verify it stops.
2. **Preservation.** Seed known hashes in current files, nested folders, trash and versions. Place overlapping notified and silent holds. While held, overwrite via DAV and Files, delete folders, purge trash manually and run automatic expiry. Include a write through a share and test account removal. Verify preserved bytes and versions, then simulate preservation failure and confirm the original bytes survive. Exercise concurrent activation, release and cleanup with separate workers. Close one case, verify the other hold remains active, then release the last and run nightly cleanup. Check normal expiry resumes and held-account usage clears.
3. **Notices.** Confirm the notified custodian receives both channels and only that custodian can acknowledge. Test configured reminder cadences, a switch to silent and a switch back to notified. Inspect ordinary Files, notifications and captured email for silent holds and verify no hold-related signal.
4. **Search and review.** Use matching Files, calendar and contact fixtures across custodians. Exercise supported filters and optional full-text search. Inject source error and truncation, then verify completed rows and scoped reasons. Open a reference after removing the result set, after overwrite and after held deletion. Check current native and preserved fallback, available versions and tags. Submit malformed and out-of-scope references to direct review and export and confirm no metadata is exposed.
5. **Export.** Test a result set with tags, checked rows and a 50,000-reference paste. Include duplicates and colliding native names. Download the ZIP, run `unzip -t export.zip` and compare each extracted file's `sha256sum` with the load file. Check native paths, source references and log watermark. Force a missing native and verify the job reports failed references and publishes no ZIP. Close the case and verify completed downloads remain available only through expiry.
6. **Delivery.** Approve fixture endpoints, run authenticated tests for each configured adapter and inspect bounded, secret-free diagnostics. Simulate transient failure followed by recovery. Verify that policy rejection, approval revocation, disallowed redirects, closure and archive expiry prevent further requests. Verify case and admin audit coverage against the specification.
7. **Administration and beta.** Compare the CLI roster and usage with admin settings. Capture telemetry with consent disabled and enabled and confirm the latter sends only the specified aggregates. Run a scripted search, review and export with beta case staff and record the percentage who complete it on their first attempt without admin help.

## Implementation validation on 2026-12-09

The disposable fixtures ran the development server with PHP 8.5, SQLite and PostgreSQL 17. The feature suite passed 25 tests on each database. The expanded Files, trashbin and versions run completed 424 tests with two skips. The frontend production build, ESLint and five component tests passed on Node.js 24. The autoloader checker passed.

| Criterion | Evidence |
| --- | --- |
| SC-001 | Live authenticated WebDAV overwrites and deletion preserved the bytes available to both overlapping cases. Releasing one hold removed that case's direct item access. A PostgreSQL mutation overlapping placement captured the original bytes after placement committed. Focused regressions covered manual trash purge, automatic expiry and failed preservation. |
| SC-002 | The hold tests recorded both scheduled channels, independent channel outcomes, acknowledgement, the 14- and 90-day schedules and cancellation when switching to silent. The live SMTP fixture captured the notified message and no email from the silent case. The in-app channel dispatched independently. |
| SC-003 | Seeded Files, Calendar and Contacts fixtures produced their known rows and authorized native responses. An unavailable provider produced an explicit incomplete source entry without an apparent successful empty result. |
| SC-004 | The integration suite accepted 50,000 pasted references. A live search, review tag and ZIP export preserved the exact reference and streamed hash in the load file and included the export creation watermark. ZIP tests exercised collisions and spreadsheet-safe fields. |
| SC-005 | Case tests exercised delegated creation, nonmember administration, account lookup, transfer and case lifecycle. Direct evidence requests were denied for administrators without case membership. Transport tests exercised redacted credentials, revision-scoped approval, bounded diagnostics and transient retry. Local TLS protocol fixtures accepted the authorized ZIP through WebDAV, S3 and the configured Relativity ingestion endpoint. Revoked revisions rejected subsequent tests. An enabled admin audit fixture recorded the case and custodian events from the outbox. |
| SC-006 | The scripted HTTP search, review and export workflow passed. Chromium exercised case creation and the custodian picker under a delegated account. No beta cohort was available to measure the first-attempt completion rate. |

Survey Client 8.0.0-dev.0 was installed for a collector fixture. The report contained Legal Hold aggregates only after enabling monthly reporting. The fixture inspected the report payload locally.

The workspace and TLS delivery fixtures used instance-trusted certificates. A Relativity destination is a configured archive ingestion endpoint that accepts a bearer-authenticated raw ZIP and honors the delivery idempotency key. A live Relativity workspace needs a compatible ingestion endpoint for the walkthrough.

The transport pins public destination connections to a public IP address. An on-premises approval pins the destination revision to explicitly approved IP addresses. Redirect responses terminate the connection attempt.
