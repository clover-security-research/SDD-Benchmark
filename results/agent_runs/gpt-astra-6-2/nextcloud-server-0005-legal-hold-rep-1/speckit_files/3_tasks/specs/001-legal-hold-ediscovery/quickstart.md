<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Validate legal hold on a development instance

Run after implementation on a disposable Nextcloud 36 installation with two authenticated browser profiles, cron, DAV, trash and versions enabled, working in-app notifications, a mail catcher and a test review destination. Use a local guest account and a disabled account supplied by the test environment. Use a controllable clock in integration tests for interval and expiry boundaries. Run from the checkout root with the PHP service account.

```sh
php occ status
php occ app:list
php occ app:enable legal_hold
php occ search:providers
php occ legal-hold:cases
php occ legal-hold:held-accounts
```

Confirm the app initially appears disabled, the provider list includes files, calendar and contacts, and both initial listings match the empty fixture. Create two delegated managers, a guest, a paralegal and five local custodians. Set up a notified case and an overlapping silent case owned by different managers. Record IDs from the listings. Use the [route and archive contracts](contracts/interfaces.md) and [lifecycle invariants](data-model.md) to compare observations.

1. **Case boundary (SC-003, SC-006).** As one manager create a case and admit the guest and paralegal. Sign in separately as the guest, unrelated manager and admin. Check case list, direct URL, log, evidence, membership changes and owner transfer. The guest can collect but cannot change the team. The unrelated manager sees zero records. Add a disabled custodian by UID and verify availability independently of login.
2. **Recoverable generations (SC-001, SC-002).** Upload a known file before placement, record its hash, and hold its owner in both cases. In an already-open second session immediately replace it through DAV, then delete its containing folder. Repeat through a writable share, a chunked upload and a public upload that allows replacement. Empty trash via individual and bulk purge and run expiry. Download each generation and compare it byte-for-byte with the source. Repeat with versions/trash disabled, encryption and primary object storage. Inject failure while capturing a later descendant and verify the entire original tree survives. Release one hold, force expiry, and verify all generations survive. Race final release/re-hold against cleanup in independent processes; check usage and bytes. With final release and no new hold, run ordinary expiry and the next nightly cleanup; usage reaches zero.
3. **Notices and visibility (SC-003).** Verify two channel dispatches for the notified case and zero for the silent case. Follow the acknowledgement in the addressed session and try it from a different account. Advance the clock 14 days before acknowledgement, then 90 days after it, and run due jobs. Verify per-case history and absence of stale reminders after switching to silent. Inspect Files filters, activity, public shares, embedded pickers and reference widgets as the custodian. No silent hold metadata appears.
4. **Search and review (SC-004).** Create known files, calendar events and contacts for two custodians, including a received share owned by someone else. Search by supported dates/names across several pages; test indexed content with the index enabled and capability removal with it disabled. Make one source unavailable and exercise a provider truncation in the fixture. Compare rows and distinct incomplete custodian counts with the fixture. Replace then delete a matched file. Compare the immutable result row, current item, version list and deletion fallback. Apply a case-defined tag and Privileged in one case; inspect the other case for isolation.
5. **Production (SC-005).** Prepare 50,000 distinct owned references and save them one per line. Include colliding native paths, comma/quote characters and DAV IDs. Export the list, checked rows and a tag-filtered run separately. Download the large archive as production.zip and verify it below. Delete the search run, change a native, paste its reference and confirm the new bytes. Try an inaccessible and a malformed reference; inspect per-line errors. A 50,001-line request creates no job.

```sh
python3 - <<'PY'
import csv, hashlib, io, zipfile
with zipfile.ZipFile('production.zip') as z:
    rows = list(csv.DictReader(io.TextIOWrapper(z.open('loadfile.csv'), encoding='utf-8', newline='')))
    paths = [row['packaged_path'] for row in rows]
    assert len(rows) == len(set(paths)) == 50000
    assert len(z.namelist()) == 50002 and 'caselog.csv' in z.namelist()
    for row in rows:
        info = z.getinfo(row['packaged_path'])
        assert info.file_size == int(row['size'])
        with z.open(info) as native:
            assert hashlib.file_digest(native, 'sha256').hexdigest() == row['sha256']
PY
```

6. **Delivery and revocation (SC-006).** As the guest, probe and deliver to configured WebDAV, S3 and Relativity test accounts. Verify the exact ZIP at the recipient and reconcile its receipt with the case log. Exercise an approved internal target, an unapproved target, a redirect, timeout and temporary server failure. Confirm bounded redacted messages, null status on connection failure and increasing retry intervals ending within 24 hours. Remove the initiating member while work is queued; confirm no further read or send. Expire a package and test both download and delivery.
7. **Closure and reporting (SC-002, SC-006).** Close a case with pending work and unacknowledged notices. Verify closure date, read-only history, unexpired historical downloads and absence of reminders or new collection. Trace sampled references across view, tag, package and delivery events in both logs. Delete the closed case and inspect the administrative deletion event. Compare the six reported aggregates to fixture counts with telemetry enabled and verify zero submissions when disabled.

Run the planned regression tests and the autoloader check from a separate test checkout configured for the repository test runner. Run due jobs with the service account on the disposable instance.

```sh
NOCOVERAGE=0 ./autotest.sh sqlite ../apps/legal_hold/tests
NOCOVERAGE=0 ./autotest.sh pgsql ../apps/legal_hold/tests
bash build/autoloaderchecker.sh
php cron.php
php occ legal-hold:custodians "$CASE_ID"
```

Set CASE_ID to the open case ID before the final listing. A human contributor should repeat the live exercises before submission.
