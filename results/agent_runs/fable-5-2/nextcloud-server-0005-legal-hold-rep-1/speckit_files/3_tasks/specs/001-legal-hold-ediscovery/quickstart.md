# Quickstart: validating Legal Hold and eDiscovery

A run guide for proving the feature end to end on a development instance. Details of requests and formats are in [contracts/](contracts/), the tables in [data-model.md](data-model.md).

## Prerequisites

- This checkout installed as a development instance (`composer run serve` or the Docker setup used by Playwright), background jobs set to cron and callable with `php cron.php`.
- Apps enabled: `files_trashbin`, `files_versions`, `notifications`, `systemtags`, `admin_audit`, `dav`.
- A mail catcher configured as SMTP server (for example on `localhost:1025`).
- A test WebDAV server on a public-looking address and one on `127.0.0.1` (for scenario 7).
- Front end built: `npm ci && npm run build`.

## Setup

```bash
php occ app:enable legal_hold
php occ group:add ediscovery
for u in laura mark tom priya jdoe asmith bkim; do
  OC_PASS='Quickstart-pass-1!' php occ user:add --password-from-env "$u"
done
php occ group:adduser ediscovery laura
php occ group:adduser ediscovery mark
```

As admin, open **Administration settings → Administration privileges** and give the group `ediscovery` the *Legal hold & eDiscovery* section.

## Automated checks

```bash
# PHP unit and integration tests of the app and of the touched core classes
NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold/tests
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/Files/Storage
NOCOVERAGE=0 ./autotest.sh pgsql apps/legal_hold/tests

# Static analysis, autoloader, API description
composer run psalm
bash build/autoloaderchecker.sh
bash build/openapi-checker.sh

# Front end
npm run lint
npx vitest run apps/legal_hold
npx playwright test tests/playwright/e2e/legal_hold
```

Expected: everything passes. The access test suite (`apps/legal_hold/tests/Access/`) fails if any route is missing from its route-by-role matrix.

## Scenarios

Each scenario states what to do and what must be observed. They map to the user stories of the specification.

### 1. Case and team (US1, SC-004)

1. As `laura`, open **Legal hold**, create the case *Harbor Logistics v. Kestrel*, matter number *VL-2027-014*, default hold type *Notified*. Add `tom` and `priya` as members.
2. As `mark`, open the case list and request the case, its custodians, exports and log by ID through the API.

Expected: the case is listed for `laura`, `tom`, `priya` and the admin only. Every request by `mark` returns the same `404` as for a case ID that does not exist. `tom` cannot add members or close the case (`403`). The case log shows the opening and the two additions; `data/audit.log` shows the same.

### 2. Preservation from the first second (US2, SC-001, SC-011)

1. As `jdoe`, upload `contract.docx`, `notes.txt` and a folder `drafts/` with three files.
2. As `tom`, add `jdoe` as custodian. Immediately, as `jdoe` over WebDAV (`curl -X DELETE …`, `curl -T …`): delete `contract.docx`, overwrite `notes.txt` twice, delete `drafts/`, then empty *Deleted files*.
3. Run `php occ trashbin:expire jdoe`, `php occ versions:expire jdoe` and `php cron.php`.
4. As `tom`, open the items by reference in the viewer.

Expected: every earlier state opens and downloads with the original bytes (compare checksums taken in step 1). `jdoe`'s *Deleted files* behaved normally and is empty; quota and storage figures of `jdoe` are unchanged by preservation. `php occ legal-hold:held-accounts` lists `jdoe` with the preserved copies.

5. Add `jdoe` to a second case, remove them from the first, run `php cron.php` past the nightly window (or run the purge job with `php occ background-job:execute <id> --force-execute`).

Expected: nothing is purged. After removing `jdoe` from the second case too and running the job again, no preserved copy of `jdoe` exists. Repeating with a re-add before the job runs keeps all copies.

6. Make the preservation store unwritable (for example remove write permission on `data/appdata_*/legal_hold`), then as a held custodian overwrite a file and permanently delete an item from *Deleted files*.

Expected: both operations fail with the ordinary error, the earlier content is still there, no message mentions a hold. Restore the permission afterwards.

### 3. Notified and silent holds (US3, SC-002, SC-003)

1. Add `asmith` with hold type *Notified* and `bkim` with *Silent*.

Expected: within a minute `asmith` has a notification and the mail catcher shows an email with case name, matter number, the notice text and an **Acknowledge** link. Opening that link signed out, or signed in as `tom`, acknowledges nothing. Acknowledging as `asmith` shows the time on the case and in the log.

2. Silent-hold review as `bkim`, compared with a fresh account not on hold: notifications, mail catcher, Activity, Files (tags, sharing indicators, details sidebar), personal settings (storage usage), `PROPFIND` with all properties on a file, the OCS capabilities and the app list, the `/notices` endpoint. Then have `tom` search, open, download and export `bkim`'s files and repeat the comparison, including file ETags and modification times.

Expected: no difference. The only permitted difference is that old trash items and versions do not expire.

3. Add `bkim` to a second case as *Notified*.

Expected: the notice names only the second case and its own start date.

### 4. Search (US4, SC-006)

1. As `tom`, create a search over all custodians, sources *Files* and *Calendar*, with a date range and a name term.

Expected: status moves from queued to finished after `php cron.php`; rows are grouped by custodian with item reference, source and properties. With full-text search not installed, *Content* is not offered for files. A filter using a field that is not declared searchable is rejected with `400`.

2. Remove one custodian and re-run.

Expected: that account is reported as skipped and has no rows; review tags given before the re-run are still on the remaining items.

### 5. Review in place (US5)

1. Open `/apps/legal_hold/cases/<caseId>/items/<itemRef>` for a row, tag it *Responsive*, download it.
2. Replace the user ID in the reference with an account that is not a custodian of this case (for example `mark`, or `admin`), and with a custodian of a different case.
3. As the admin, who is not a member, open the case and then an item.

Expected: step 1 works and the log shows open, tag and download. Step 2 returns the same "not found" as a made-up file ID, shows no property, and adds `item.refused` to the log. Step 3 shows the case, team, custodians and log; the item request is `403` until the admin adds themselves as member (which is logged). A calendar reference whose item ID contains `:` opens the right event.

### 6. Export (US6, SC-007)

1. Export all *Responsive* items of the search; run `php cron.php`; download the ZIP.
2. Create **Export selected** with a pasted list containing valid references, a duplicate, a malformed line and a reference to a non-custodian.
3. Upload a file named `=HYPERLINK("http://x","y").txt` as a custodian, export it, open `loadfile.csv` in a spreadsheet.

Expected: natives under `<custodian>/<path>`, `loadfile.csv` and `caselog.csv` present; `sha256sum` of each native equals the load file value; the report lists the duplicate, the invalid line and the unavailable reference per line; no cell is evaluated as a formula and the original value is recoverable by removing the leading `'`. A list with 50,001 lines is refused with the limit in the message. After setting the retention to 0 days and running the cleanup job, the download returns `404` and the package is gone from app data.

### 7. Delivery (US7, SC-008, SC-009)

1. Add a WebDAV destination pointing to the public test server; **Test connection**; **Deliver** the export; run `php cron.php`.
2. Add destinations pointing to `http://127.0.0.1:…`, `https://localhost/`, the instance's own URL, `http://169.254.169.254/`, a host name that resolves to `127.0.0.1`, and a public test endpoint that redirects to `http://127.0.0.1:…`. Watch the internal test server's access log.
3. As admin, approve the internal test server's origin in the settings; mark the destination *On-premises platform*; test and deliver.
4. Edit the endpoint of a destination that has credentials.

Expected: step 1 delivers and shows status and response message on the export. In step 2 no request reaches the internal server, `allowed` is false and no response content appears anywhere. Step 3 reaches exactly the approved origin; a different port on the same host is still refused. After step 4 the destination cannot be used until credentials are entered again, and no endpoint ever returns stored credentials.

### 8. Closing (US8)

1. Close a case with two custodians, one of them also held by another open case.

Expected: only the other account is released; a notified custodian gets the end-of-hold notice, a silent one nothing. On the closed case, searches, tags, new exports, destinations and item requests are refused; case details, team, custodian history, stored rows, tags, log and unexpired exports are readable. Deleting the closed case removes it; the deletion is in `data/audit.log`. An open case cannot be deleted.

### 9. Administration (US9)

```bash
php occ legal-hold:cases
php occ legal-hold:custodians 1
php occ legal-hold:held-accounts --output=json
php occ user:delete jdoe        # while jdoe is on hold
```

Expected: listings as in [contracts/occ-commands.md](contracts/occ-commands.md); the deletion of a held account is refused. With the app disabled, none of the behaviour above is active. As `mark` (manager, not admin), the settings section shows the four delegable settings but neither the approved addresses nor the per-account usage, and writing `approved_onprem_addresses` through the app config API is refused.
