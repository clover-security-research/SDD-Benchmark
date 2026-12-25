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

## Validation record

Run of 2026-12-25 on this checkout: PHP 8.3 built-in web server in a container, background jobs through `php cron.php`, requests sent with `curl` against the OCS and WebDAV endpoints. All scenarios were run on SQLite; a condensed pass (case and team, preservation, notices, refused account deletion, search, item review, export with digest check, closing and deletion) was repeated on PostgreSQL 16 with the same results and no error in the server log. The app `notifications` and a mail catcher were not available on those instances; what could not be checked for that reason is listed under *Not validated*.

### Automated checks

| Check | Result |
|---|---|
| `./autotest.sh sqlite apps/legal_hold/tests` | 930 tests, 3805 assertions, all pass |
| `./autotest.sh pgsql apps/legal_hold/tests` (PostgreSQL 16) | 930 tests, 3805 assertions, all pass |
| `apps/files_trashbin/tests`, `apps/files_versions/tests` | 145 and 97 tests, no failures (1 skipped in versions) |
| `tests/lib/Encryption/ManagerTest.php`, `tests/lib/Files/Storage/LocalTest.php`, `tests/lib/Files/ObjectStore/ObjectStoreStorageTest.php` | 12, 119 and 103 tests, no failures (1 skipped) |
| `tests/lib/Files/Storage/Wrapper/EncryptionTest.php` | Cannot run as checked in on this setup: the class has no `DB` group and 102 existing tests fail with "not allowed to access the database", as does the one added test. With the group added temporarily all 178 tests pass. |
| Psalm over `apps/legal_hold/lib` and the touched core storage classes | No findings apart from the three console commands, which are entered in `build/psalm-baseline.xml` like the commands of the other apps. A run over the whole repository was not done. |
| PHP coding style, autoloader, `apps/legal_hold/openapi.json` and merged `openapi.json` | Clean, regenerated without differences |
| `npm run lint`, `npx vitest run apps/legal_hold`, front-end build | Clean, 60 tests pass, build succeeds |
| `npx playwright test tests/playwright/e2e/legal_hold --workers=1` | 7 tests pass (Chromium, server from `tests/playwright/start-nextcloud-server.js`). With the local default of parallel workers, two tests fail at sign-in because the SQLite test server answers `500` with "database is locked" in core's login; CI runs with one worker. |

### Scenarios

| Scenario | Outcome |
|---|---|
| 1. Case and team | Passed through the API: an account without the delegated section gets `403` on creating a case; an outsider and a missing case get the identical `404 Case not found`; an observing administrator can read the case but gets `403` on custodian items. |
| 2. Preservation | Passed: placing a hold leaves ETag, modification time, size, tags and quota of the custodian's files unchanged; an overwrite keeps the old content as a version; deleting and emptying the trash creates a preserved copy that does not count against the custodian's quota; after the release the nightly job removes the copies. |
| 3. Notified and silent holds | Partly by hand, the notice page and its acknowledgement also through Playwright: the silent custodian has an empty `/notices` list and no app menu entry; the notified custodian gets the notice (recorded with `no_email_address`, as the account had none) and can acknowledge it, other accounts get `404 Notice not found`. Not compared: notifications, email, Activity and the Files interface (see *Not validated*). |
| 4. Search | Passed for the sources `files`, `calendar` and `contacts` being offered, an invalid filter being refused with `400`, and searches finishing through cron with result rows. |
| 5. Review | Passed: live and preserved states are shown; every refusal is `404 Item not found`; downloads are sent as attachment with `nosniff`, `application/octet-stream` and `default-src 'none'`; signed out gives `401`. |
| 6. Export | Passed: export by search and by pasted list; the package digest equals the recorded SHA-256; natives match the digests in `loadfile.csv`; the report lists the unavailable and the invalid line; a copy purged from the trash is exported from the preserved copy. The formula-injection and 50,001-line cases are covered by tests only. |
| 7. Delivery | Passed, see below. |
| 8. Closing | Passed: a member cannot close; an open case cannot be deleted; on the closed case new exports and item requests give `403 case_closed` while exports stay listed and downloadable; the accounts are released; deletion by the owner removes the case and its packages; with `admin_audit` logging enabled the opening, hold, closing and deletion are in `data/audit.log`. |
| 9. Administration | Passed for the three `occ` commands, the settings endpoints and the refusals below. |

### Silent-hold review (R7)

The "Legal hold" marker tag is invisible to and not assignable by ordinary accounts, and it is only set while none of the account's holds is silent. When a hold of an account becomes silent, by adding the account to a case or by changing the hold type, the markers set earlier are removed from its files (`MarkerService::unmarkAccount()`). On the live instance a silent hold left the WebDAV properties, ETags, modification times, tags and quota of the custodian's files unchanged before and after a team member searched, opened, downloaded and exported them.

The storage wrapper is registered through `BeforeFileSystemSetupEvent`; registering it at boot made the server log a warning on every request.

### Egress scenarios (scenario 7)

| Destination | Result |
|---|---|
| Ordinary, `https://localhost:8080/…` (the instance itself) | `allowed: false`, "The address is not allowed for this destination", no request sent |
| Ordinary, `http://example.com/dav/` | `allowed: false` (not https) |
| Ordinary, `https://10.0.0.5/dav/` and `https://169.254.169.254/` | `allowed: false`; a delivery to it stays in `retrying` with the same neutral message and no response content |
| On-premises flag on an address that is not approved, and on another port of an approved host | Refused when saving with `400` |
| Approving an address as a case manager who is not an administrator, also through the app config API | `403` |
| On-premises, `http://localhost:8080/…` approved by the administrator with the http allowance | Test connection answers `207`; two exports are delivered with `201` and arrive as `legal-hold-export-<case>-<export>.zip` |
| Endpoint of a destination changed | `hasCredentials` becomes false and the destination is refused with "Enter the credentials of this destination first"; no endpoint returns stored credentials |

The run showed that names known only to the server's hosts file did not resolve, so an approved on-premises platform addressed that way could not be reached; `HostResolver` now falls back to the system resolver when DNS has no answer. The addresses found that way pass the same checks and the connection is pinned to them.

Redirects to internal addresses and host names resolving to internal addresses were not run against real servers; they are covered by `apps/legal_hold/tests/Delivery/`.

### Account deletion (R6)

`php occ user:delete` on a held account prints "Account is on legal hold and cannot be deleted", exits with 1 and keeps the account. An account that is not on hold is deleted as before. The LDAP cleanup (`ldap:check-user`, the background cleanup job) was not run, no LDAP server being available; it goes through the same `BeforeUserDeletedEvent` listener.

With the app disabled, none of the behaviour is active: writes are not preserved and the deletion of a custodian's account goes through, leaving the custodian row behind.

### Throughput without holds (SC-013) and search volume (SC-006)

Overwrite and delete, measured inside one PHP process to keep the request start-up out of the numbers: 500 files of an account that is on no hold are written, overwritten and deleted through `OC\Files\View` (versions and trash bin enabled, local storage, SQLite), alternating between the app enabled and disabled.

| Round | Overwrite, enabled | Overwrite, disabled | Delete, enabled | Delete, disabled |
|---|---|---|---|---|
| 1 | 64.5 ms | 61.8 ms | 99.9 ms | 75.4 ms |
| 2 | 58.6 ms | 57.3 ms | 61.4 ms | 56.1 ms |
| 3 | 56.7 ms | 56.0 ms | 64.0 ms | 60.6 ms |

Leaving out the first round, which includes warming up: overwrite about 2 % slower, delete about 7 % slower with the app enabled. The same comparison over WebDAV (40 requests per round, three rounds) varied by ±30 % between rounds in both states and showed no difference beyond that.

Search volume: ten accounts with 100,000 file cache entries each (rows inserted directly into the file cache, no content on disk), all custodians of one case, one search over the source `files` without a filter. The search finished with 1,000,000 result rows 513 s after it started, in three runs of the background job (240 s budget each, cron called right after each run), about 48 s per 100,000 files. The time between requesting the search and the first job run depends on the cron interval and is not included.

Not measured: searches with content terms, calendars and contacts at volume, object storage, and PostgreSQL or MySQL at volume.

### Not validated

- MySQL, Oracle and object storage as primary storage; on PostgreSQL only the condensed pass named above.
- The front end beyond what the seven Playwright tests cover (case and team, notices, item review, export); in particular the search builder, destinations and settings views, and the silent-hold comparison of the Files interface.
- Notifications (app not installed) and emails (no mail catcher): notices were only checked through the `/notices` endpoint and the case log.
- LDAP cleanup of held accounts.
- Delivery to a real S3 service.
- Server-side encryption with a master key together with a hold.
