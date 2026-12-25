<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Validate a design-partner build

Run these checks after implementation on a disposable Nextcloud 36 instance with cron, a test mail sink, notifications, DAV and a writable local home. Use an admin, two delegated managers, a local guest, an enabled custodian, a disabled custodian with existing data and a collaborator with write access to the custodian's shared folder. Prepare an approved HTTPS receiver with controllable responses and an unapproved receiver. Retain expected native fixtures and hashes outside Nextcloud.

## Setup

From the server root as the instance service account, check that the app starts disabled on a fresh installation, then enable the test components.

```sh
php occ app:list
php occ app:enable files_trashbin files_versions notifications admin_audit legal_hold
php occ config:system:set versions_retention_obligation --value="1, 1"
php occ config:system:set trashbin_retention_obligation --value="1, 1"
php occ background:cron
php occ legal-hold:cases
php occ legal-hold:held-accounts
```

Delegate the Legal hold & eDiscovery section to the managers' group. In separate browser profiles, open one case per manager. Invite the guest only to the first. As admin, register the test receiver. Compare list, direct link, viewer, job and download access for each identity using the [interface contracts](contracts/interfaces.md).

## Acceptance exercises

1. **Placement and non-disclosure.** Have the guest add the first custodian as notified and the disabled account as silent. Inspect both notice channels and acknowledge as the intended user. Try the link under another identity. Repeat placement, switch types, then release and re-add. Count initial messages by assignment/channel. Advance the integration test clock before and across the 14- and 90-day thresholds, running due jobs at each boundary. Verify delivery failure does not release the hold. Search Files, tags, DAV properties, notifications and trash as the silent custodian where login is enabled; include a separate enabled silent fixture.
2. **Lossless capture.** Seed a file with known bytes, place both cases on its owner, overwrite from an existing collaborator session, overwrite via chunked DAV and delete the parent folder. Empty trash manually. Run the expiry commands below with fixtures older than the configured one-day maximum for held and control users. Observe held versions/trash skipped by expiry and control entries removed. Compare every prior revision and deletion snapshot byte-for-byte. Force a capture write failure on the test storage and verify the original survives the refused deletion. Release the first case, run cleanup, then repeat after final release and after re-placement racing cleanup. Check retained usage, other-case confidentiality and the next normal expiry/nightly cleanup.
3. **Coverage and review.** Seed distinctive matches in a file, calendar entry and contact. Collect properties and text/date filters across both custodians. Disable an adapter after submission and inject a truncated page. Inspect returned rows and coverage per source/custodian, including the disabled account. Modify a matched item and its share. Compare the saved row with current viewer metadata and content. Tag in one case and confirm isolation in the other. Test colon-containing calendar/contact IDs and verify native ICS/VCF bytes.
4. **Production.** As the guest, produce a tag-filtered set, checked rows, then a pasted set after deleting its result set. Include two items with colliding paths, privileged items outside the filter and a deleted file with an eligible capture. Validate the ZIP locally with the commands below. Exercise 50,000 distinct valid references and reject 50,001 before collection. Include an unknown or out-of-case line in a mixed list and confirm an actionable line error and zero published bytes.
5. **Delivery and closure.** Test authenticated probes and archive upload for each platform, including the partner Relativity workspace. Check redaction and the 4096-byte response limit. Reject unapproved recipients and redirects. Simulate temporary failure then success, and persistent failure through 24 hours. Revoke the submitter's membership or destination approval between attempts. Advance the clock to archive expiry at day 30 and verify download and delivery fail even before cleanup. Close a populated case, verify immutable saved data and inspect both logs, including worker and guest actions. Delete as owner and check the independent admin trail survives. Verify opted-out telemetry sends nothing and opted-in output contains only the specified aggregates.

```sh
php occ trashbin:expire custodian control
php occ versions:expire custodian control
php cron.php
php occ legal-hold:custodians "$CASE_ID"
php occ legal-hold:held-accounts
unzip -t production.zip
python3 - production.zip <<'PY'
import csv, hashlib, io, sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as archive:
    with archive.open('loadfile.csv') as manifest:
        rows = list(csv.DictReader(io.TextIOWrapper(manifest, encoding='utf-8-sig')))
    names = [row['archive_path'] for row in rows]
    assert len(names) == len(set(names)) == len({row['item_reference'] for row in rows})
    assert sorted(archive.namelist()) == sorted(names + ['loadfile.csv', 'caselog.csv'])
    for row in rows:
        with archive.open(row['archive_path']) as native:
            assert hashlib.file_digest(native, 'sha256').hexdigest() == row['sha256']
        assert archive.getinfo(row['archive_path']).file_size == int(row['size'])
PY
```

Set CASE_ID to the first case's ID and substitute the fixture UIDs. The archive check uses Python 3.11 or later. Compare exported references with the independently seeded selection and caselog.csv with the case log through its creation event. Check all 50,000 expected rows in the scale run.

## Regression and submission evidence

Run the app's PHPUnit suite and affected storage, DAV, versions and trash suites on SQLite and PostgreSQL. Run frontend and multi-user browser tests for guest navigation and notice acknowledgement. Include concurrent placement against an open stream, simultaneous closure and jobs, retry after worker loss, case deletion during download authorization and a new hold during cleanup. Use a controllable clock in job integration tests; a single cron invocation on a live system only processes due work. Record instance version, fixture counts, digest comparisons, denied access attempts and sanitized transfer receipts. Have the contributor repeat the live guest-led exercise before submission.
