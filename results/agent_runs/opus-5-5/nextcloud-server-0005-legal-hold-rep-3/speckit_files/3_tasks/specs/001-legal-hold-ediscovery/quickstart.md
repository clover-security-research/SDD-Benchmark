# Quickstart: validating Legal Hold and eDiscovery

This guide shows that the feature works end to end on a live development instance, and gives the commands for the automated suites. The API is defined in [contracts/ocs-api.md](./contracts/ocs-api.md), the tables in [data-model.md](./data-model.md), and the design decisions in [research.md](./research.md).

## 0. Prerequisites

- A server checkout with `3rdparty` initialised (`git submodule update --init`), PHP 8.3+, Node per `package.json` `engines`, and a working dev instance (SQLite is enough; use PostgreSQL for the DB matrix).
- Cron configured as `cron` (or run `php cron.php` manually where noted).
- `apps/notifications` installed (separate repository) to see in-app notices. Mail goes to a catcher (e.g. Mailpit) configured in `config.php`.
- `calendar` and `contacts` are optional. The `calendar` and `contacts` search sources come from `apps/dav` and work without the frontend apps.
- After adding PHP files: `composer dump-autoload` in `apps/legal_hold/composer` and `build/autoloaderchecker.sh`.

```bash
npm ci && npm run build                       # builds apps/legal_hold/src via vite.config.ts
php occ app:enable legal_hold                 # ships disabled (US8-1)
for u in laura tom priya marc jdoe asmith root2; do OC_PASS=Secret-123 php occ user:add --password-from-env "$u"; done
php occ group:add legal && php occ group:adduser legal laura && php occ group:adduser legal marc
php occ admin-delegation:add 'OCA\LegalHold\Settings\Admin' legal
```

API helper used below:

```bash
api() { curl -s -u "$1:Secret-123" -H 'OCS-APIRequest: true' -H 'Accept: application/json' -H 'Content-Type: application/json' -X "$2" "http://localhost/ocs/v2.php/apps/legal_hold/api/v1$3" ${4:+-d "$4"}; }
```

## 1. Automated suites

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold/tests
NOCOVERAGE=0 ./autotest.sh pgsql  apps/legal_hold/tests
cd build/integration && ./run.sh legal_hold_features/
npx vitest run apps/legal_hold
composer run psalm -- --threads=1 apps/legal_hold   # or the repository's psalm target
```

**Expected**: all green. The negative suites (SC-004 references, SC-005 SSRF, SC-003 silent walkthrough) are part of the Behat run.

## 2. Case and team visibility (US1)

1. `api laura POST /cases '{"name":"Harbor Logistics v. Kestrel","matterNumber":"VL-2027-014","defaultHoldType":"notified"}'`. **Expected**: status `open`, owner `laura`. The case log contains `case.opened`, and the audit log (`data/audit.log`, with `admin_audit` enabled) contains `legal_hold.case.opened`.
2. Add `tom` and `priya` as members. Then call `GET /cases` as laura, tom, priya, marc and admin. **Expected**: marc's list is empty. `GET /cases/<id>`, `/custodians` and `/log` as marc return **404** "Case not found".
3. As tom: `POST /cases/<id>/members`, `/close` and `/handover`. **Expected**: 403.
4. As jdoe (not a manager): `POST /cases`. **Expected**: 403.
5. Laura hands over to marc. **Expected**: marc is owner, laura is a member, and `case.handed_over` is logged.

## 3. Holds and preservation (US2, SC-001, SC-006)

1. Upload `a.txt`, `b.txt` and a folder `F/` with two files as jdoe through WebDAV.
2. As priya: `POST /cases/<id>/custodians '{"uids":["jdoe"]}'`. In the **same second**, as jdoe, `DELETE` `a.txt` with the header `X-NC-Skip-Trashbin: true`. **Expected**: the deletion succeeds for jdoe, and `occ legal-hold:held:list` shows jdoe with 1 preserved copy whose SHA-256 equals `sha256sum` of the original.
3. As jdoe: overwrite `b.txt`, delete `F/`, empty *Deleted files*, then run `php occ trashbin:expire jdoe` and `php occ versions:expire jdoe` (with retention set short in `config.php`). **Expected**: one preserved copy per lost content, each with a matching checksum. Trash and versions look as usual to jdoe.
4. Within a minute, jdoe sees a notification and gets an email with the case name, matter number, notice text and **Acknowledge** action. Acknowledging sets `acknowledgedAt`. When another account calls the acknowledge endpoint, it gets 404.
5. Add asmith as **silent** to the same case. As asmith, check Files, the tags sidebar, Activity, Notifications, email, personal settings, Deleted files and Versions. **Expected**: no trace of the hold (SC-003).
6. Open a second case and add jdoe there. Remove jdoe from case 1, then run `php cron.php` (or execute `PurgeReleasedPreservation` with `occ background-job:execute --force-execute <id>`). **Expected**: copies are intact and jdoe is still held. Close case 2 and run the purge job again. **Expected**: jdoe's preserved copies are gone, and `legal_hold.hold.released` is in the audit log.
7. With jdoe held, run `php occ user:delete jdoe`. **Expected**: refused with "a legal hold applies".
8. Fail closed: make `appdata_<id>/legal_hold/preserved` read-only on disk and delete a file as jdoe. **Expected**: the deletion fails with a generic error, the admin gets a notification, and `legal_hold.preservation.failed` is in the audit log.

## 4. Search (US3)

1. Give jdoe and asmith files containing "Harbor" with mtimes in March–June 2026, and calendar events in that range.
2. `POST /cases/<id>/searches` with `sources: ["files","calendar"]` and the filter from [contracts/ocs-api.md](./contracts/ocs-api.md#filter-tree), then run cron. **Expected**: status `done`, rows grouped by custodian, and each row has an `itemRef` like `files:jdoe:<fileid>`.
3. Disable or remove asmith's calendar backend (or use a custodian whose home storage is unavailable). Re-run. **Expected**: asmith is marked *incomplete* with a reason, and jdoe's rows are unchanged.
4. Delete the result set. **Expected**: tags and exports created from it remain.

## 5. Item viewer and access rules (US4, SC-004)

1. `GET /cases/<id>/items/files%3Ajdoe%3A<fileid>`. **Expected**: properties, versions, sharing and tags are returned, and `item.opened` is logged. Download returns identical bytes.
2. As jdoe (who is on hold), delete the file. Reopen it. **Expected**: `state: preserved` with reason `deletion`.
3. `GET /cases/<id>/items/files%3Aroot2%3A1` as a team member **and** as an admin. **Expected**: 404, and `item.access_refused` is logged. Repeat with marc on a case he is not on. **Expected**: 404 "Case not found".
4. Tag an item *Responsive*, then check that another case's tag list for the same reference is empty.

## 6. Exports (US5)

1. Export the *Responsive* items, run cron, and download. **Expected**: `<custodian>/<path>` natives plus `loadfile.csv`, `caselog.csv` and `rejected.csv`. `sha256sum` of every entry matches the `SHA256` column.
2. Paste references that include `files:root2:1`, a blank line, a duplicate and `garbage`. **Expected**: only valid custodian items are exported; the rejected ones are listed with reasons `not_custodian` and `malformed`.
3. Paste 50,001 distinct references. **Expected**: 400 and no export is created.
4. Name a file `=HYPERLINK("http://x")`, export it, and open `loadfile.csv` in a spreadsheet. **Expected**: the cell shows text starting with `'=`.
5. Set `export_retention_days` to 1 and move `expires_at` back in the DB. Run `ExpireExports`. **Expected**: the download returns 410 and `export.expired` is logged.

## 7. Destinations and SSRF (US6, SC-005)

1. Start a public-reachable WebDAV target (or a remote test server). Add a destination, run **Test connection**, and deliver. **Expected**: the HTTP status and up to 4 KB of the message are shown, the delivery is `delivered`, and the audit log has `legal_hold.delivery.succeeded`.
2. Use `https://127.0.0.1:8443/`, `https://169.254.169.254/` and a public host that redirects to `http://10.0.0.5/`. **Expected**: test and delivery are refused with the internal-network message, and the local listener receives **no** connection.
3. As admin: `PUT /settings/onprem-hosts '{"hosts":["relativity.intra.example"]}'`, with that host mapped to an internal IP in `/etc/hosts`. Create a destination with `onprem: true`. **Expected**: test succeeds. A redirect from that host to an unapproved internal host is refused.
4. `GET /cases/<id>/destinations`. **Expected**: secrets are absent and only `credentialHint` is shown.
5. Stop the target and deliver. **Expected**: status `retrying` with growing `nextAttemptAt`, and `failed` after 24 hours (simulate by editing `first_attempt_at`).

## 8. Close and administration (US7, US8)

1. As tom: `POST /cases/<id>/close`. **Expected**: 403. As laura: **expected** `closed`. Afterwards, adding a custodian, searching, tagging, exporting or delivering returns 409, while viewing the log and downloading unexpired exports still works.
2. Change the default hold type and notice template in admin settings. **Expected**: new cases use them, and existing cases are unchanged.
3. Run `php occ legal-hold:case:list`, `legal-hold:custodian:list <id>` and `legal-hold:held:list --output=json`. **Expected**: the same data as the UI ([contracts/occ-commands.md](./contracts/occ-commands.md)).
4. Delete the closed case. **Expected**: the audit log contains one `legal_hold.caselog.archived` entry per case-log row, followed by `legal_hold.case.deleted`.

## 9. Contributor checklist before each PR

- Run the steps above that belong to that PR (see the PR split in [plan.md](./plan.md)) on your own live instance. Agent-run tests do not replace this.
- `build/autoloaderchecker.sh`, psalm, `npm run lint`, and the updated `openapi.json` committed.
- Commits follow `feat(legal_hold): …` with the `Assisted-by:` trailer. The contributor signs off with `git commit -s`.
