<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->
# Validation after implementation

Use a disposable Nextcloud 36 installation with repository dependencies installed, writable private staging, cron, DAV, trash, versions, notifications, a mail catcher and approved test receivers. Run occ as the server user. Use separate disposable databases for automated tests.

```sh
npm run build
npm test -- apps/legal_hold
bash build/autoloaderchecker.sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold
NOCOVERAGE=0 ./autotest.sh pgsql apps/legal_hold
php occ app:list
php occ app:enable legal_hold
php occ group:add counsel
php occ group:adduser counsel laura
php occ legal-hold:cases
```

Create Laura (UID laura) before group assignment, another manager, a local guest, a collaborator and five custodians in Users. Disable one custodian after seeding. Confirm default disabled state before enabling. Delegate the section to counsel and add the second manager. Use [interface rules](contracts/interfaces.md) and [state transitions](data-model.md) as expected outcomes. Run scheduled work with `php -f cron.php` when due. Use an injected clock in integration tests for long intervals.

1. **Confidentiality (SC-02)** Open separate cases. Invite the guest to one and add custodians as guest. Check membership edits fail, unrelated direct links reveal nothing and outside admins can inspect individual items but cannot export. Transfer ownership, revoke the guest during queued work and confirm subsequent requests and retries stop.
2. **Capture (SC-01/02)** Before placement open a collaborator session and share a seeded folder. Record SHA-256 for every revision. Place overlapping silent holds, immediately overwrite via share, replace via DAV, delete the folder and empty trash. Compare every recovered revision by digest. Simulate private storage failure and expect blocked deletion, neutral error and private admin alert. Verify no notice, activity, quota or ordinary tag change. Compare expiry against an unheld control and confirm retention skips classified files.
3. **Notices** Hold the disabled account with failing mail and verify protection. For an enabled notified account verify both channels within 60 seconds. Check day 14 reminder, acknowledge twice and verify first timestamp and next reminder at +90 days. Switch silent then notified and verify cancellation and fresh issuance.
4. **Collection (SC-03)** Seed 3,214 uniquely identifiable Harbor matches across five owners (four groups of 643 and one of 642) spanning files, appointments and contacts. Compare paged references with fixture inventory. Repeat with truncation and unavailable source and check exact incomplete groups. Change then delete a file, compare snapshot, live details and preserved fallback. Delete results and reopen reference in two cases with different tags.
5. **Production (SC-04)** Exercise tag and checked selections. Paste 50,000 owned references including duplicate names, then repeat with one extra line. Expect rejection before reads on overflow or invalid scope. Test missing originals separately. Extract a complete ZIP into an empty directory and run the check below from that directory for the large fixture.

```sh
python3 - <<'PY'
import csv, hashlib, pathlib
with open('loadfile.csv', newline='') as f:
    rows = list(csv.DictReader(f))
assert len(rows) == len({r['reference'] for r in rows}) == len({r['path'] for r in rows}) == 50000
for r in rows:
    p = pathlib.Path(r['path'])
    assert p.stat().st_size == int(r['byte_size'])
    with p.open('rb') as f:
        assert hashlib.file_digest(f, 'sha256').hexdigest() == r['sha256']
PY
```

Use Python 3.11+ for this check. Compare each reference and custodian against the seed inventory. Test authenticated receivers of all three types, approved redirects and rejected unapproved targets. Fail first upload then succeed, compare both ZIPs with sha256sum and check safe attempt history. Simulate persistent failure through 24 hours and expiry at 30 days.

6. **Release and audit (SC-01/05)** Run `php occ legal-hold:custodians CASE_ID` with the actual ID and `php occ legal-hold:held-accounts` after each closure. Verify first closure freezes work but retains snapshots, logs and ready downloads. Verify final release clears classification, next expiry resumes and nightly cleanup removes expired copies. Repeat with re-placement before cleanup. Delete case and independently reconstruct actions including failed transfers from admin history. Verify tamper detection and compare reporting with consent off and on.
7. **Usability (SC-06)** Have four partner teams independently perform assigned workflows. Record unaided completion and confidence. Require at least three teams to complete and score at least 4/5. Human contributors must repeat live behavior checks before submission.
