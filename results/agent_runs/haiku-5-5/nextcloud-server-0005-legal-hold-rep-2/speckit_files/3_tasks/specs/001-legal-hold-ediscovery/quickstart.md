# Quickstart: Legal Hold and eDiscovery

**Feature**: 001-legal-hold-ediscovery | **Plan**: [plan.md](plan.md) | **Contracts**: [rest-api.md](contracts/rest-api.md), [occ-commands.md](contracts/occ-commands.md), [export-format.md](contracts/export-format.md), [core-purge-events.md](contracts/core-purge-events.md)

This guide proves end to end that the feature works on a live instance. It is a run guide: it does not repeat the implementation. Each scenario lists the steps and the expected result, and maps to the user story it validates.

## Prerequisites

- A Nextcloud instance built from this checkout, with PHP 8.3 and a supported database. SQLite is enough for scenarios 1 to 6. Use PostgreSQL or MariaDB for the load test in scenario 7.
- The search providers for Files, Calendars and Contacts enabled (A-12).
- Admin access, and `occ` on the server.
- For scenario 5: a WebDAV test server, and a second host on an internal address.
- Mail configured with a test mail sink, so notices can be read.

Test accounts used below:

| Account | Role |
|---------|------|
| `admin` | Instance admin |
| `edisc1` | eDiscovery manager (member of the delegated group `ediscovery`) |
| `edisc2` | Second eDiscovery manager |
| `counsel` | Guest account, outside counsel |
| `custodian1`, `custodian2` | Accounts that will be held |

## Setup

```bash
# From the instance root
php occ app:enable legal_hold
php occ group:add ediscovery
php occ group:adduser ediscovery edisc1
php occ group:adduser ediscovery edisc2
php occ user:add --display-name="Outside Counsel" counsel   # then make it a guest per your setup
php occ admin-delegation:add <LegalHoldAdminSettingClass> ediscovery   # class from apps/legal_hold/lib/Settings
```

The app ships disabled by default (FR-042). The first `app:enable` is the only time it is enabled by hand.

For the Files and Calendars searches, put some files and events for `custodian1` and `custodian2` that contain the term `merger`.

## Scenario 1: Hold preserves a deleted file and an overwritten file (US1)

Validates: SC-001, FR-012, FR-013, FR-014.

1. As `edisc1`, open a case named `Test matter` with matter number `T-001`. Default hold type `notified`.
2. Add `custodian1` as a custodian.
3. Check the mail sink: one email with the case name, matter number, hold text and an Acknowledge button. Check the bell icon for `custodian1`: one notification (SC-002, within 5 minutes).
4. As `custodian1`, create `a.txt` with content `v1`, then overwrite it with `v2`. Then delete `b.txt`.
5. Set the trash and version expiry to aggressive values, then run the background jobs: `php occ background-job:execute <job-id>`, or wait for the scheduled run.
6. As `edisc1`, open the custodian's preserved items. The overwritten `v1` and the deleted `b.txt` content are both retrievable.

Expected: 100% of the deleted and overwritten content is retrievable, including after the expiry runs (SC-001). Check the case log for `custodian.added` and `notice.sent`.

## Scenario 2: Silent hold is invisible to the custodian (US1, SC-003)

Validates: FR-011, FR-019, A-6.

1. As `edisc1`, add `custodian2` with hold type `silent`.
2. As `custodian2`, check Files, the notification bell and the mail sink.
3. As `custodian2`, delete a file and check that the file is in *Deleted files*.

Expected: no notification, email, reminder or hold tag is visible to `custodian2` (SC-003). Note: if `custodian2` is an instance admin, the hidden tag is visible to them. That is a known limit (research R-5) and must be recorded in the review.

## Scenario 3: Acknowledgement and reminder timing (US1 s6, s7)

Validates: FR-010.

1. Use a notified custodian. As that custodian, press **Acknowledge** on the notice.
2. Check the custodian row on the case: `acknowledgedAt` is set.
3. Advance the clock or use the reminder job's test hook, then run the reminder job. An acknowledged custodian receives no reminder before 90 days. An unacknowledged one receives a reminder after 14 days.

Expected: reminders follow the 14-day and 90-day intervals (FR-010).

## Scenario 4: Two cases and the hold release (US1 s8, s9; US6 s1)

Validates: FR-015, FR-016, FR-017, SC-010.

1. As `edisc1`, open `Case A` and `Case B`. Add `custodian1` to both.
2. Remove `custodian1` from `Case A`. Check that `custodian1` is still held (`occ legal_hold:held:list` lists it with `Case B`).
3. Close `Case B`. Check the hold is released (`occ legal_hold:held:list` no longer lists `custodian1`).
4. Run the trash and version expiry jobs. Expiry now runs for `custodian1`.
5. Run the nightly cleanup. The preserved copies for `custodian1` are removed (`occ legal_hold:metrics` shows `preservedBytes` back to 0 for that account).

Expected: the hold holds until the last open case releases it (A-2). Releasing it resumes expiry and removes preserved copies by the nightly job (FR-017, SC-010).

## Scenario 5: Case access and no-existence leak (US2)

Validates: FR-005, FR-004, FR-030, SC-004.

1. As `edisc1`, open `Case A`. Add `counsel` as a member.
2. As `counsel`, open `Case A` and run a search. Check that the owner-only actions fail: add a member, close, delete, hand over. Expected: refused, and the refusal does not appear in the case log as a success.
3. As `edisc2`, check the case list. `Case A` must not appear. Open `Case A` by URL. Expected: `404` with the same message as for an unknown ID (no existence leak).
4. As `admin`, check the case list. `Case A` must appear.
5. As `edisc1`, hand `Case A` over to `edisc2`. Check the case log shows the change.

Expected: 0 users outside the case team (except admins) can see the case, its items or its log, through list views or direct links (SC-004).

## Scenario 6: Search, item viewer and review tags (US3)

Validates: FR-020 to FR-028, SC-005 (small form).

1. As `counsel`, start a search with scope `all custodians`, sources `Files` and `Calendars`, a modified date range and the term `merger`.
2. Watch the progress on the case. The result set appears grouped by custodian.
3. Make one custodian unreadable (for example, disable a search provider for that account in test), re-run the search. That custodian is marked *incomplete* with a reason, and the other custodians are complete (FR-022).
4. Open an item from the result set at `/apps/legal_hold/cases/<caseId>/items/files:custodian1:<id>`. Check the viewer shows the preview, path, owner, size, checksum, dates, versions and sharing.
5. Edit the file as `custodian1`, then reopen the item. Expected: the current version and current sharing are shown (FR-026).
6. Delete the file as `custodian1`, then reopen the item. Expected: it opens from the preserved copy and is labelled as such.
7. Tag the item `Responsive`. Check the case log has `tag.changed`.
8. Delete the result set. Expected: the review tag remains (US3 s7).

## Scenario 7: Export and load file (US4, SC-006)

Validates: FR-031 to FR-035.

1. Create an export from the result set with tag filter `Responsive`.
2. Download the archive after it is built. Check that it contains `custodian1/...`, `loadfile.csv` and `caselog.csv`.
3. Recompute the SHA-256 of every native file in the archive and compare with `loadfile.csv`.
4. Create an export from a pasted list of 50,001 lines. Expected: refused with the limit in the message (US4 s4).
5. Create an export from a pasted list with three invalid lines and ten valid ones. Expected: the export runs, lists the three rejected lines with a reason, and exports the ten (FR-035).
6. Load test: an export of about 3,000 items with a SQLite instance. Record the build time and the SHA-256 match rate. SC-006 requires 100% match.

## Scenario 8: Destinations, on-premises flag and delivery (US5)

Validates: FR-036 to FR-041, A-8, SC-008.

1. As `edisc1`, add a WebDAV destination to the test server with credentials. Check the credentials are not returned by a later read (FR-037).
2. Run *Test connection*. Expected: the HTTP status and the first 4 KB of the response, within 30 seconds.
3. Add a destination whose endpoint resolves to an internal address, **not** marked on-premises. Run *Test connection*. Expected: refused with `internal_address_refused` (US5 s4).
4. Mark a destination on-premises and point it to an internal address. Run *Test connection*. Expected: connection succeeds (US5 s3).
5. Deliver an export to the working destination. Expected: status `delivered`, with `lastHttpStatus` and `lastResponse`.
6. Stop the test server, deliver again. Expected: `retrying` with an increasing attempt count and `lastError`. Restart the server before 24 hours. Expected: delivered (SC-008).
7. Point a destination at a URL that redirects to another host. Expected: the redirect is followed and the final response is recorded (FR-041).

## Scenario 9: Case close (US6)

Validates: FR-001, FR-016, SC-009.

1. Close a case with two custodians, one also on another open case. Check the shared custodian stays held and the other is released.
2. As a member, try to add a custodian, run a search, tag an item and create an export. Expected: each refused with `case_closed`.
3. Open the case log. Expected: it shows every action and remains readable.
4. Check the admin audit log has `legal_hold.case.closed`.

## Scenario 10: Admin commands and delegation (FR-042 to FR-047)

1. `occ legal_hold:case:list`, `occ legal_hold:custodian:list <caseId>` and `occ legal_hold:held:list` return the expected entries.
2. `occ legal_hold:metrics` refuses to run until `legal_hold.metrics_opt_in` is set, then prints the metrics.
3. As `edisc1` (not an admin), open the admin settings. Expected: the *Legal hold & eDiscovery* section is visible and settings can be changed (FR-043).

## Automated checks

Run these before any manual test. They must pass.

```bash
# PHP unit and integration tests for the new app (SQLite)
NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold

# Same for the core purge-event changes
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_trashbin
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_versions

# Frontend unit tests
npm test

# Autoloader check, required when a PHP file is added (AGENTS.md)
build/autoloaderchecker.sh

# OpenAPI document for the app
build/openapi-checker.sh
```

## Known limits to record in review

- The Files UI cannot filter by the hidden *Legal hold* tag for non-admin managers (research R-5). Managers use the item and custodian views instead.
- An instance admin who is also a silent custodian can see the hidden tag (R-5).
- Team-wide `allow_local_remote_servers` lets destinations reach internal addresses regardless of the on-premises flag (R-10).
- `files_retention` skipping tagged files (FR-019) is in a separate app, not in this checkout. It is a cross-repository change (A-13).
