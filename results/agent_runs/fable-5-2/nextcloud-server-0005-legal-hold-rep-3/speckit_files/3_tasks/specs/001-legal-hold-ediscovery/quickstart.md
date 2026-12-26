# Quickstart: validating Legal Hold and eDiscovery

**Feature**: `001-legal-hold-ediscovery`

This guide proves the feature end to end on a development instance. It contains no implementation. Interfaces are described in [contracts/](contracts/), data in [data-model.md](data-model.md).

## Prerequisites

- A development instance of this checkout (Nextcloud 36 dev, PHP 8.3) with SQLite or PostgreSQL, background jobs set to cron, and a mail catcher configured as SMTP server.
- Server-side encryption disabled (see research R3.5).
- `files_trashbin`, `files_versions` and `dav` enabled (default). `admin_audit` enabled to check audit entries.
- Frontend built: `npm ci && npm run build`.
- Accounts: `admin` (instance administrator), `laura` and `erin` in group `ediscovery`, `tom`, guest-like account `priya`, custodians `jdoe` and `asmith`, bystander `bob`. Give `jdoe` and `asmith` a few files, one calendar event and one contact each; share one of `bob`'s files with `jdoe`.

```bash
./occ app:enable legal_hold
./occ background-job:worker --once   # or: php cron.php, whenever "run background jobs" is written below
```

In **Administration settings → Administration privileges**, delegate *Legal hold & eDiscovery* to group `ediscovery`.

## Automated checks

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold/tests      # PHP unit and integration tests
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_trashbin/tests  # expiry veto event
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_versions/tests
npm run test -- apps/legal_hold                              # Vitest
npm run lint -- apps/legal_hold && npm run stylelint
composer run cs:check && composer run psalm
build/autoloaderchecker.sh && build/openapi-checker.sh
```

Expected: all green. The PHP suite must contain, and these are the ones to look at first:

| Test | Proves |
|---|---|
| Access matrix: every route × every role × open/closed | FR-004 to FR-008, SC-003; identical 404 for "no role" and "no such case" |
| Item paths: view, preview, download, tag, export request, export build, each with a reference to a non-custodian account | FR-044, SC-004 |
| Preservation: delete, overwrite, empty trash, single trash delete, trash expiry, version expiry, quota-driven cleanup, move to another storage, folder delete, delete by share recipient | FR-017 to FR-021, SC-001 |
| Hold starts mid-process: hold placed after the storage was mounted is honoured by the next operation | FR-016 |
| Two cases: release from one keeps the hold and all copies | FR-015, SC-002 |
| Failure to preserve blocks the operation | FR-022 |
| Silent-hold diff: PROPFIND (all properties), capabilities, quota, trash and versions listings, notifications for a silently held account equal those of a control account | FR-035, SC-005 |
| Endpoint guard: loopback, private, link-local, IPv6 forms, decimal/hex host forms, instance's own host, DNS answer with one private address, redirect to each of these, with `allow_local_remote_servers` both off and on | FR-058 to FR-060, SC-011 |
| Archive: `../` and absolute names, duplicates, formula-like names; checksum of each entry equals the load file | FR-053, SC-009 |

## Manual scenarios

### 1. Case and need-to-know (US1)

1. As `laura`, open **Legal hold**, create case "Harbor" with matter number `M-2026-014`, default hold type *Notified*. Add `tom` and `priya` as members.
2. As `tom`, `priya`: the case is listed. As `erin` and `bob`: it is not, and opening its address shows the same "not found" page as for case ID `999999`.
3. As `tom`: add-member, close and delete controls are absent, and the corresponding API calls return 403.
4. As `laura`, remove `priya`; as `priya`, reload: not found.

Expected: as described; the case log shows the opening and the member changes.

### 2. Preservation (US2)

1. As `tom`, add `jdoe` as custodian (hold type *Silent* for now).
2. Immediately, as `jdoe` over WebDAV: delete `a.txt`, overwrite `b.txt` twice, delete folder `Old/`. Then empty *Deleted files*.
3. `./occ trashbin:expire jdoe`, `./occ versions:expire jdoe`, run background jobs.
4. As `tom`, open the items by reference (from an earlier search, or `files:jdoe:<file id>`).

Expected: every deleted file and every earlier content of `b.txt` opens, marked as deleted or as an earlier version; `jdoe`'s *Deleted files* is empty and their storage usage equals what an unheld account would show. `./occ legal-hold:held` lists `jdoe` with a non-zero size.

5. Open a second case as `laura`, add `jdoe` there too, then remove `jdoe` from "Harbor". Run background jobs twice.

Expected: `jdoe` is still listed by `legal-hold:held`, nothing was purged.

6. As `admin`, try to delete account `jdoe`.

Expected: refused with a message to release the hold first.

### 3. Notices and silence (US3)

1. Add `asmith` with hold type *Notified*.

Expected: within seconds a notification for `asmith` and an email in the mail catcher, both with case name, matter number and notice text, in plain text.

2. Open the email's link in a private window (not signed in), then signed in as `bob`.

Expected: login page, then "not found"; the case still shows "not acknowledged".

3. As `asmith`, open the notice and choose **Acknowledge**.

Expected: acknowledgement with time on the case and in the case log.

4. As `jdoe` (silent): look at Files, *Deleted files*, versions, notifications, activity, personal settings, and the output of `curl -u jdoe:… -X PROPFIND` on the files root with `<allprop/>`.

Expected: no difference from `bob`.

5. Change `asmith` to *Silent*.

Expected: the notification disappears for `asmith`; the case warns that the custodian has already been informed.

### 4. Search (US4)

1. As `tom`, search all custodians in *Files* and *Calendars*, modified in a range, name or content contains "Harbor". Run background jobs.

Expected: a result set grouped by custodian; the file `bob` shared with `jdoe` is marked "not covered by preservation".

2. Disable `asmith`'s storage (for example rename their data directory) and re-run.

Expected: `asmith` is *incomplete* with a reason; `jdoe`'s results are complete.

3. Call the create-search API with `scope: ["bob"]`.

Expected: 400.

### 5. Review in place (US5)

1. Open `files:jdoe:<id>` in the case: preview, properties, versions, share status, tags. Tag it *Responsive*. Download it.
2. Open `files:bob:<id of any file of bob>` in the same case, as `tom` and as `laura`; request its preview and download URL directly; add it to a pasted export list.

Expected for 2: the same "not found" as for `files:jdoe:999999999`; three `item_refused` entries in the case log; the export report lists it as "not available in this case".

3. As `admin` (not on the team), open `files:jdoe:<id>`.

Expected: not found.

4. As `jdoe`: check activity and notifications.

Expected: no trace of `tom`'s access.

### 6. Export (US6)

1. Export the *Responsive* items of the result set. Run background jobs. Download the archive.

```bash
unzip -q M-2026-014-1.zip -d export && cd export
# every checksum in the load file must match (column names: see contracts/export-archive.md)
python3 - <<'EOF'
import csv, hashlib
for row in csv.DictReader(open('loadfile.csv', encoding='utf-8-sig')):
    assert hashlib.sha256(open(row['archive_path'], 'rb').read()).hexdigest() == row['sha256'], row
print('ok')
EOF
```

Expected: `ok`; originals under `jdoe/…`; `caselog.csv` present.

2. Paste a list with one valid reference, one malformed line and one reference to `bob`; choose **Export selected**. Paste 50,001 lines.

Expected: first export has one item and a report with two entries; the second request is refused.

3. Set export retention to 0 days in the administration section for a new export, run background jobs.

Expected: the new export is gone and its download returns not found.

### 7. Delivery (US7)

1. Add a WebDAV destination pointing at a public test server; **Test connection**.

Expected: status code and the first 4 KB of the answer as plain text. Reloading the destination never shows the password.

2. Add destinations with endpoints `https://localhost/…`, `https://127.0.0.1/…`, `https://[::1]/…`, `http://169.254.169.254/latest/meta-data/`, the instance's own URL, and a public host that redirects to `http://127.0.0.1/`.

Expected: all refused on save, or for the redirect on test, without any request reaching the internal address (check the web server log).

3. Start a WebDAV server on the internal network. As `tom`, tick **On-premises platform**: refused. As `admin`, add its host to the approved hosts; as `tom`, tick again, test and deliver.

Expected: accepted only after approval; the archive arrives with the same SHA-256 as the download; delivery status *delivered*.

4. Stop the server and deliver again.

Expected: status *retrying* with growing pauses; after closing the case, retries stop.

### 8. Close and delete (US8)

1. With `jdoe` in two open cases and `asmith` in one, close "Harbor" as `laura`.

Expected: case read-only; items no longer open from it; `legal-hold:held` still lists `jdoe` and no longer lists `asmith`; after the nightly job ran (`./occ background-job:execute <id of PurgePreservedJob> --force-execute`), `asmith`'s preserved data is gone and `jdoe`'s is intact.

2. Delete the closed case.

Expected: gone for everyone; the audit log has the deletion.

### 9. Administration (US9)

1. As `erin` (delegated, not administrator), open the administration section.

Expected: defaults are editable; held accounts, preserved-data usage and approved hosts are not shown, and their API routes return 403.

2. `./occ legal-hold:cases --output=json`, `./occ legal-hold:custodians 1`, `./occ legal-hold:held`.

Expected: lists as in [contracts/occ-commands.md](contracts/occ-commands.md).

## Performance check (SC-008)

Seed 10 accounts with 100,000 small files each (`./occ files:scan` after generating them on disk), add them to a case, search all with a date filter, and run cron every five minutes.

Expected: the result set is complete, or names the incomplete custodians, within 30 minutes.
