<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Validation guide

Run after implementation on disposable Nextcloud 36 installations. Use a separate test checkout for autotest because it resets test data. Install repository dependencies and enable PHP zip. From the root run:

```sh
npm ci
npm run build
npx vitest run apps/legal_hold
NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/legal_hold/tests
```

On a fresh live instance as the web server user confirm Legal hold starts disabled. Configure SMTP to a test inbox, notifications, versions, trash, compatible retention, audit logging and a minute cron runner for the exercise.

```sh
php occ app:list
php occ app:enable admin_audit
php occ app:enable legal_hold
php occ background:cron
php occ search:providers
php occ legal-hold:cases
php cron.php
```

Use separate browser profiles for admin, managers Laura and Max, member Tom, local guest Priya and custodians. Include five reachable users, one disabled user and an unheld control. Use the [interfaces](contracts/interfaces.md) and [state rules](data-model.md) as expected results.

1. Delegate both managers. Create independent cases and invite Tom and Priya to Laura's. Verify Max cannot list or open Laura's case. Test guest operations and denied governance. Remove Priya during queued work and verify links and work stop. Reinvite her. Transfer ownership to Max and verify Laura loses access. Check admin governance without operational membership.
2. Place five notified holds. Check both channels within five minutes, confirm one recipient and try another user's confirmation. Verify independent dates. Use a controlled test clock for days 14 and 90, switches and disabled delivery failure. Inspect with `php occ legal-hold:custodians CASE_ID` replacing CASE_ID and `php occ legal-hold:held-accounts`.
3. Hold another owner silently in both cases. Record SHA-256 before each shared overwrite, stream replacement and folder deletion. Purge single and bulk trash. Compare private capture bytes against every digest in the integration fixture. Simulate storage failure and verify old bytes survive with a generic error. Compare activity, tags, quota, mail and shared views to control. Run expiry and retention on aged fixtures. Only controls expire. Close one case, then the other after production tests. Race re-hold against nightly cleanup. Verify protection persists until final release, then next expiry runs normally and next eligible nightly run leaves zero copies.
4. Import a known manifest of 3,214 matching Harbor items dated March through June 2026 across Files, Calendars and Contacts plus unrelated controls. Search all pages and compare unique references to manifest. Repeat with truncated calendar and unavailable account fixtures including zero rows. Check saved properties after edit, deleted original after path reuse, labels across cases and direct viewer after set removal.
5. Export Responsive, checked and pasted selections. Use a fixture of 50,000 valid distinct references and append one more line for rejection. Try an unauthorized row. Verify failed validation starts no collection. Download as production.zip and run:

```sh
unzip -t production.zip
python3 - <<'PY'
import csv, hashlib, io, zipfile
with zipfile.ZipFile('production.zip') as z:
    rows = list(csv.DictReader(io.TextIOWrapper(z.open('loadfile.csv'), encoding='utf8')))
    assert len(rows) == len({r['reference'] for r in rows}) == 50000
    assert len(set(z.namelist())) == len(z.namelist()) == 50002
    assert 'caselog.csv' in z.namelist()
    for row in rows:
        with z.open(row['archive_path']) as f:
            assert hashlib.file_digest(f, 'sha256').hexdigest() == row['sha256']
PY
```

6. Compare paths, colliding names and bytes to fixture manifest. Test all three receivers with approved and denied redirects. Simulate temporary failure then recovery and persistent failure through 24 hours. Verify attempt times, sanitized excerpts and no secrets. Remove a custodian before download. Test closure separately with unchanged roster, then advance 30 days and verify archive removal and retry cancellation.
7. Reconcile both logs by event ID against the exercise and exported log cutoff. Delete a closed case and confirm surviving admin history. Verify telemetry off, then inspect opted-in aggregates for identifiers. Record independent human live results. In beta require at least three of four partner teams to finish unaided after setup and rate clarity at least 4/5.
