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
