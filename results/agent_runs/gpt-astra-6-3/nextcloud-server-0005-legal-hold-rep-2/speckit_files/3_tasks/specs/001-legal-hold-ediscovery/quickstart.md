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
