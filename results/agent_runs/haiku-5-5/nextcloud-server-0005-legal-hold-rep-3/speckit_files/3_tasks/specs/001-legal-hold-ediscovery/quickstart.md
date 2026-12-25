# Quickstart: Legal Hold and eDiscovery

**Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

This guide proves the feature works end to end. It does not repeat the design; see the links above.

## 1. Prerequisites

- A checkout of this repository on branch `001-legal-hold-ediscovery`.
- PHP 8.3 with the extensions in `composer.json` (including `ext-zip`).
- Node.js and npm matching `package.json`.
- A test database: SQLite for quick runs, PostgreSQL for the second pass.
- Three local test accounts: `case-owner` and `em-manager` in the group `ediscovery`, `custodian-a` and `custodian-b` in no special group, and a guest `outside-counsel`.
- Admin account `admin`.

## 2. Build and unit tests

```bash
# from the repository root
npm ci
npm run build
npm test                                   # Vitest, frontend unit tests

NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold
NOCOVERAGE=0 ./autotest.sh pgsql apps/legal_hold
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_trashbin
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_versions
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Search
```

Expected: all pass. The last three check the core seams in `contracts/core-seams.md` and the account-scoped search providers that exist today.

Static checks:

```bash
build/psalm-checker.sh
build/autoloaderchecker.sh      # required because new PHP files are added
```

## 3. Enable the feature

```bash
occ app:enable legal_hold
```

The feature is off by default (FR-050). Before enabling, confirm that a held check is not run for non-held accounts: upload a file as `custodian-b`, delete it, and confirm the trash behaves as before.

Set in **Administration settings > Legal hold**:

- eDiscovery manager group: `ediscovery`.
- Default hold type: `notified`.
- Notice text: any test text.
- Reminder intervals: 14 and 90 days (defaults).
- Export retention: 30 days.

## 4. Scenario A: cases and team (US1)

1. Log in as `em-manager`. Create a case: name `Test case`, matter number `M-001`, default hold type `notified`.
2. Confirm the case is in the list and the owner is `em-manager`.
3. Log in as `case-owner`. Confirm the case is not in the list (not owner or member).
4. As `em-manager`, add `outside-counsel` as a member. Log in as `outside-counsel` and confirm the case is listed and opens.
5. As `outside-counsel`, try to add a member. Expect `403`.
6. As `admin`, confirm the case list shows every case.

Expected: matches spec US1 acceptance scenarios 1 to 5.

## 5. Scenario B: notified and silent holds (US2)

1. On `Test case`, add `custodian-a` as a notified custodian and `custodian-b` as silent (change the hold type on add).
2. Log in as `custodian-a`. Expect one bell notification and one email (check the mail log). Acknowledge the notice and confirm the acknowledgement time shows on the case.
3. Log in as `custodian-b`. Check the notifications list, the email log, the Files view and the activity stream. Expect no reference to the case, the hold or the notice (SC-003).
4. Change `custodian-b` to notified. Expect the notice at the time of change (scenario 5).

Reminders: run the reminder job with the clock advanced (or use the occ job runner) and confirm a reminder at 14 days when not acknowledged and every 90 days after acknowledgement.

## 6. Scenario C: preservation (US3, SC-001, SC-002)

As `custodian-a` (held):

1. Create `keep-1.txt` with content `v1`.
2. Overwrite it with content `v2` (WebDAV PUT or Files upload).
3. Create `keep-2.txt`, delete it, then empty the deleted-files area.
4. Create `keep-3.txt` and delete it after the hold is placed.

As `em-manager`:

5. Open the case, find `keep-1.txt` and confirm the preserved copy `v1` exists in the item viewer.
6. Confirm `keep-2.txt` is recoverable from its preserved copy.
7. Confirm `keep-3.txt` is not restored, but its trash entry is not purged (trash expiry is paused).
8. In Files as `em-manager`, filter by the `Legal hold` tag and confirm `keep-1.txt` appears. As `custodian-a`, confirm the tag is not visible.

Expiry check: set a short trash retention and version retention, run `occ trashbin:expire` and `occ versions:expire` (the commands in `apps/files_trashbin/lib/Command/` and `apps/files_versions/lib/Command/`), and confirm no item or version of `custodian-a` is removed (SC-002).

## 7. Scenario D: search, viewer and tags (US4)

1. Create a search with scope `all custodians`, sources `files` and `calendars`, a date range and a text term.
2. Confirm the result set appears with rows grouped by custodian, and that a custodian with an unavailable provider is marked incomplete with a reason.
3. Open one item in the viewer. Check the reference (`files:<uid>:<id>`), preview, versions, sharing and tags.
4. Tag it `Responsive` and `Privileged`. Confirm the tags are stored for this case and item only: create a second case with the same item held and confirm its tags are empty.
5. Download the original and check the case log shows the download.

## 8. Scenario E: export (US5, SC-007)

1. Export the result set filtered by one review tag. Confirm only tagged items are in the package.
2. Paste a list of 5 references including one unknown reference and one over the limit (50 001 lines, expect refusal).
3. When the export completes, unzip it and check:
   - a folder per custodian with the native files,
   - `loadfile.csv` with one row per item,
   - the SHA-256 of each native file matches its `sha256` column (`sha256sum` the files and compare),
   - `caselog.csv` is present and `notfound.csv` lists the unknown reference.
4. Check the export's expiry date is 30 days ahead.

## 9. Scenario F: review-platform delivery (US6)

1. Start a WebDAV test server reachable from the instance (for example a local container).
2. As `em-manager`, add a WebDAV destination pointing at it. Do not mark it on-premises. Run Test connection against a local address and confirm the connection is refused.
3. As `admin`, mark the destination on-premises. Run Test connection again. Expect the status and the first 4 KB of the response.
4. Deliver the export. Confirm the delivery status appears on the export.
5. Stop the test server, deliver again and confirm the status shows a retry with a growing wait.
6. Check the destination page: the credentials are never shown again after saving.

## 10. Scenario G: close, release and cleanup (US7, SC-010)

1. Hold `custodian-a` in two cases (`Test case` and a second case).
2. Close `Test case`. Confirm `custodian-a` is still held and the content is kept.
3. Remove `custodian-a` from the second case. Confirm the hold is released and the preserved copies are scheduled for removal.
4. Run the nightly cleanup job (`occ background-job:execute` on the job ID, or wait for the scheduled run). Confirm the preserved copies and the `Legal hold` tag are gone.
5. Run `occ trashbin:expire` and `occ versions:expire` again and confirm expiry runs for `custodian-a`.
6. Close a case with a pending export. Confirm the running job finishes and a new export is refused.

## 11. Access and audit checks (FR-042 to FR-047, SC-005, SC-009)

- As `custodian-a`, request the case API and the item viewer URL directly. Expect `404`.
- As `custodian-a`, request the notice acknowledgement for another custodian. Expect `403`.
- As `em-manager` who is not on a case, request its URLs directly. Expect `404`.
- For every action in Scenarios A to G, confirm a case log entry exists with actor, action, subject and time, and that the administration audit log has an entry for the actions in FR-046.
- Try to edit or delete a case log entry through the API and occ. Expect refusal.

## 12. Second pass on PostgreSQL

Repeat the PHP tests with `pgsql` (step 2) and run Scenarios C and G on a PostgreSQL instance.

## Done when

- All unit tests in step 2 pass on SQLite and PostgreSQL.
- Scenarios A to G produce the expected outcomes.
- The access checks in step 11 pass.
- Each run is recorded in the PR description, with the instance details and the items that did not pass.
