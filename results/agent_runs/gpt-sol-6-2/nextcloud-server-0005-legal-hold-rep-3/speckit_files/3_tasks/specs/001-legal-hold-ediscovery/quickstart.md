<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->


# Quickstart — Validate Legal Hold and eDiscovery

Run after implementation on a disposable Nextcloud 36 development instance. Install the checkout's PHP and frontend dependencies, configure SQLite and PostgreSQL test instances, run cron from the server account, and provision two PHP workers sharing the same database, lock backend and artifact store. Enable Files, Trashbin, Versions, DAV and optionally admin_audit. Use a local mail sink and controlled TLS connector fixtures for WebDAV, S3-compatible and Relativity. Use only synthetic evidence.

```sh
php occ status
php occ app:list
php occ app:enable files_legalhold
php occ legalhold:cases --output=json
php occ legalhold:held-accounts --output=json
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_legalhold/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/files_legalhold/tests
./build/autoloaderchecker.sh
```

Run `php cron.php` as the web server user for due work. Advance the clock through the integration harness for expiry and retry windows. The proposed routes, statuses and commands are in the [interface contract](contracts/interfaces.md).

1. **Place and overlap holds (SC-001/002).** Seed two custodians, an unheld control, manager, member, guest counsel and unrelated manager. Disable one custodian after seeding their files. Create two cases and place overlapping holds including one silent placement. Confirm the two notices start on notified placement and only the recipient can acknowledge. Verify reminder cadence, silent transition and no visible metadata in Files, activity or share views. Race activation in one worker against overwrite in another. Overwrite immediately after the placement request succeeds, then delete and purge trash. Compare initial and deletion-time hashes from authorized evidence. Include recursive folders, DAV chunked writes, writable streams, public/shared writes where supported, and a failing artifact store. The failing mutation must leave its source byte-identical. Release one case, run expiry and confirm the other hold survives. Release the last, verify normal scheduled expiry and nightly purge, then repeat with re-placement before cleanup.
2. **Search and review (SC-003).** Seed 3,214 known matches across Files, Calendar and Contacts. Run source-specific filters, including full-text only where supported. Simulate a missing provider and provider truncation. Verify grouping, totals and per-source coverage reasons. Tag evidence in one case and inspect another case. Delete the result set and reopen live and preserved references. Try out-of-case references, account UID reuse, a deleted custodian and disabled account. Verify scope checks on direct routes, previews and downloads.
3. **Export and deliver (SC-004/005).** Submit a tagged result set, selected rows and a 50,000-line pasted selection with duplicates, collisions, missing items and out-of-scope references. Unzip and compare every load row's byte count and SHA-256 against the archive. Verify one entry per reference, safe paths, historical log watermark and item outcomes. Test each approved connector with a temporary failure, then verify recovery and bounded terminal failure. Use controlled disallowed redirect and private endpoint fixtures and confirm zero requests with evidence or credentials reach them. Confirm revocation, credential edits and expiry stop subsequent transfers.
4. **Closure and audit (SC-006).** Queue searches, exports and deliveries, remove the actor or close the case before dispatch, and confirm stale jobs stop. Verify authorized history and unexpired export download, then verify expiry denial and deletion after cleanup. Check case and administrator event coverage against FR-021, redaction, OCC output and admin usage. Toggle telemetry opt-in and inspect the aggregate payload. Run role-based beta exercises and record unassisted completion, targeting at least 90%.

For direct verification across UI, CLI and cron, retain synthetic checksums, job outcomes and audit events as acceptance evidence. Confirm the app ships disabled on a fresh installation.
