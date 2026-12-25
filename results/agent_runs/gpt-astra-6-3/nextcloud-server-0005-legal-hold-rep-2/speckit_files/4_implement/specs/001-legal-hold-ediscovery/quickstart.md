<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->

# Live validation after implementation

Use a disposable Nextcloud 36 installation with dependencies installed, cron, mail capture, notifications, DAV, trash, versions, audit logging, a compatible retention provider and approved test destinations. Run from repository root as the instance operator. Use synthetic evidence. Repeat database tests on a separate PostgreSQL installation.

```sh
bash build/autoloaderchecker.sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/legal_hold/tests
npm test -- apps/legal_hold
npm run build
```

Use an isolated test checkout for autotest. On the live test installation verify the app starts disabled, then run

```sh
php occ app:list
php occ app:enable legal_hold
php occ background:cron
php occ legal-hold:cases
```

Configure the approved notice wording, manager group and destination profiles. Create two managers, guest, unrelated user and five custodians including one disabled after seeding. Keep another account unheld as control. Record IDs and independent checksums before each change.

1. **SC-003** — Create separate cases, invite guest, attempt guest invitation of another user, transfer ownership and remove guest. Replay saved case, item, archive and log links across all roles. Compare to [permissions](contracts/interfaces.md). Check queued work stops. Test admin inspection before joining and operations after joining.
2. **SC-001/002** — Open two sessions before placement. Place five notified holds, repeat placement and overlap one silent case. Verify five emails and five notifications start within 60 seconds. Acknowledge one. Use test clock fixtures for 14 and 90 days across two cycles. Verify transitions, absence, channel failure and zero silent indications. Compare operator output using the actual case ID.

```sh
php occ legal-hold:custodians "$CASE_ID"
php occ legal-hold:held-accounts
php cron.php
```

Immediately overwrite through owner and collaborator DAV sessions, replace by move, delete a tree and empty trash. Force a storage failure and verify blocked mutation, generic error and private alert. Run due expiry and retention jobs. Compare every revision to the fixture manifest through integration assertions. Only the control expires. Close first case, verify overlap survives, release last hold and rehold before cleanup. Verify no premature purge or retroactive access. Release again and run next nightly jobs. Expect zero remaining copies and ordinary expiry.

3. **SC-004** — Seed 3,214 Harbor matches with known dates across files, calendars and contacts. Run selected and full searches, interrupt one provider and truncate another. Compare each page to the manifest and check explicit incomplete reasons. Restore and rerun. Tag, change a file, compare snapshot to live details, delete results and reopen by reference. Delete file and recreate same path. Verify original bytes and case-local tags. Try foreign and released references.
4. **SC-005** — Exercise tag, checked and pasted exports. Use a fixture list of 50,000 distinct valid references including colliding paths. Append one line to verify rejection. Download complete ZIP as production.zip and run

```sh
unzip -t production.zip
python3 - <<'PY'
import csv, hashlib, io, zipfile
with zipfile.ZipFile('production.zip') as z:
    rows = list(csv.DictReader(io.TextIOWrapper(z.open('loadfile.csv'), encoding='utf-8-sig')))
    assert len(rows) == len({r['reference'] for r in rows}) == len({r['path'] for r in rows}) == 50000
    assert len(z.namelist()) == 50002 and 'caselog.csv' in z.namelist()
    for row in rows:
        with z.open(row['path']) as f:
            assert hashlib.file_digest(f, 'sha256').hexdigest() == row['sha256']
PY
```

Use Python 3.11+ for verification. Reconcile journal actors and timestamps. Remove one source during assembly and expect incomplete status. Test each authenticated platform, approved redirect, denied redirect with no outbound transfer, outage and recovery, changed destination and 24-hour failure. Check bounded diagnostics and absence of secrets. Advance 30 days and verify denial before cleanup and removal afterward. Verify closed-case history, deletion delay, surviving admin audit and opt-in aggregates only.

5. **SC-006** — Have four partner teams independently collect, review, deliver and explain custody. Record completion and clarity ratings. Require at least three teams to meet both conditions.

## Rollout gates

1. Use a maintenance window to enable the app and migrate the database. Drain workers, open DAV streams and long-running processes from before enablement. Restart PHP workers and cron, then check for a home wrapper on a pre-existing account in every node. Block placement until these checks pass.
2. Restrict access to app management and deployment tooling. Prevent disabling or removing Legal hold while any active hold or cleanup remains. Monitor app availability, worker health, failed captures, audit backlog and private storage capacity. Verify recovery from a coordinated database and private storage backup.
3. Obtain approval for notice wording, recipients, intervals and any deletion delay. Test authenticated acknowledgement using mail capture and the notifications app. Leaving deletion delay unset disables explicit case deletion.
4. Do not run external retention against held content until that provider dispatches the preservation policy event for the actual home owner and file, retains its lock through deletion, and defers on veto or lookup failure. Test an already queued deletion concurrently with placement and verify an unheld control.
5. In staging, approve each destination profile by name, exact HTTPS endpoint, type and resolved IPv4 addresses. Internal addresses require both internal approval and on-premises selection. Record each redirect recipient in the originating profile. Configure S3 region or Relativity workspace probe, upload and receipt paths as applicable. Exercise authenticated probes and verify uploaded bytes and receipts before enabling delivery. Keep credentials out of profiles.
6. Budget for retained revisions, private checkpoint batches, extracted native files, ZIP assembly and final publication concurrently. Measure peak usage on both temporary and private storage under realistic compression and parallel job counts. Test low-space failure and recovery before rollout.

## Validation record

Synthetic disposable Nextcloud 36 installations used PHP 8.4.28, SQLite and PostgreSQL 15. These are automated checks. Human verification and partner sign-off remain pending.

Run PHPUnit with the Nextcloud test bootstrap against disposable installed instances with the app enabled. The combined app, DNS, trash, versions, CalDAV and CardDAV suites passed on each database with 345 tests and 1,469 assertions. The bootstrap was invoked directly with PHPUnit 11.5.58. Nine Vitest tests, the production build, app manifest validation, PHP syntax, ESLint and the autoloader check passed. All 41 route handlers and 12 manifest services resolved on the SQLite installation.

- SC-001. Five PostgreSQL custodians including a disabled account, two overlapping cases and two known revisions per account. After partial release and cleanup, ten of ten independent byte comparisons passed. After final release the cleanup worker left zero bytes for these accounts. The measured operation took 1.24 seconds with 30 MiB peak PHP memory. In separate SQLite processes, placement during an open writable stream returned 409, retry after close returned 201, and the already running writer produced matching SHA-256 values on overwrite and deletion.
- SC-002. Five notified placements reached both controlled channels within the one-minute limit, including the disabled fixture. With injected time and controlled channels, the initial failure retried only mail. The reminder queue became due at days 14 and 28, then 118 and 208 after acknowledgement. Switching to silent invalidated the notice. Live controllers returned 404 to another account, accepted the custodian's acknowledgement and rejected the old notice after transition.
- SC-003. On both databases an unrelated account got 404, an invited guest could place a hold but got 403 on invitation, and removal restored 404. Closing succeeded and deletion with no configured delay returned 409. Operator reports listed cases, hold periods and distinct accounts.
- SC-004. A synthetic SQLite collection reconciled 3,212 files, one calendar event and one contact across all result pages. All three coverage records completed. Collection and reading results took 3.66 seconds with 28 MiB peak PHP memory. In a second run an index reporting incomplete coverage for one account produced an explicit gap while the other account completed. Restoring coverage and rerunning returned both accounts.
- SC-005. Single-item exports from duplicate references, tag and checked selections succeeded. Independently read the ZIP and compared native bytes, manifest and journal. Release after enqueue produced incomplete status. Closure retained download access until expiry, then access returned 404 and cleanup removed the object. A 50,001-line input returned 413.

  The 50,000-file SQLite benchmark seeded tiny, individually named files in 28.90 seconds and finished selection at 71.58 seconds from start. After interruption, the worker resumed with 100-file ZIP checkpoints and SQLite WAL synchronous mode NORMAL. The resumed assembly and readback took 537.70 seconds, with 199 MiB peak PHP memory. A near-completion disk sample measured 479 MiB in the instance data directory including the fixture and database, plus 207 MiB in worker temporary storage. These are sampled values, not an absolute peak or production sizing guidance. The 13,159,779-byte ZIP had 50,002 entries. An independent Python reader verified all 50,000 distinct references against the source file IDs, paths, generated bytes, lengths and SHA-256 values. All 103,260 journal events were ordered and attributed, including reads before interruption. A separate single-item smoke test exercised the subsequent cancellation checks. Repeat the large run after final deployment changes and validate external platform receipts and human custody review before submission.
- SC-006. No partner teams participated in this environment. Completion and clarity ratings are unobserved for all four teams. Keep the rollout gate open until at least three independent teams meet both criteria.
