# Quickstart: Validate Legal Hold and eDiscovery

Shows on a running instance that the feature works. Details are in [contracts/](contracts/) and [data-model.md](data-model.md).

## Prerequisites

- A development instance of this checkout with PHP 8.3 or later, the `3rdparty` submodule (`git submodule update --init`) and built frontend files (`npm ci && npm run build`).
- `admin_audit` enabled, system cron or manual `php cron.php`, and a mail catcher.
- The `notifications` app. For guest scenarios, the Guests app with `legal_hold` on its list of allowed apps.

```bash
occ app:enable legal_hold admin_audit
occ config:system:set log.condition apps 0 --value admin_audit   # otherwise audit.log stays empty
occ config:system:set versions_retention_obligation --value "auto, 30"   # otherwise versions:expire refuses to run
occ group:add ediscovery
for u in laura tom silent plain notified outsider; do OC_PASS='Test-pass-1234' occ user:add --password-from-env "$u"; done
occ group:adduser ediscovery laura
occ user:setting notified settings email notified@example.org
```

As instance admin, open **Administration settings → Legal hold** and appoint the group `ediscovery`.

## Automated tests

```bash
build/autoloaderchecker.sh
./autotest.sh sqlite apps/legal_hold/tests
./autotest.sh pgsql apps/legal_hold/tests
./autotest.sh sqlite apps/files_versions/tests
./autotest.sh sqlite apps/files_trashbin/tests
./autotest.sh sqlite apps/dav/tests/unit
npm run test -- apps/legal_hold
npm run playwright -- tests/playwright/e2e/legal_hold
bash build/openapi-checker.sh
```

Run the preservation tests also with encryption enabled, and with S3 as primary storage.

## Scenarios

### 1. Preservation (Story 1, SC-001)

1. As `laura`, open a case and add `silent` with a silent hold.
2. Immediately, as `silent` over WebDAV: delete a file, overwrite another three times, delete a folder, empty the trash, delete a version, restore a version.
3. Run `occ trashbin:expire`, `occ versions:expire` and `php cron.php`.

**Expected**: Every earlier content is listed as a preserved copy with the right SHA-256. `occ legal_hold:accounts:list` shows no pending copies after cron.

4. Make the app data folder read-only and overwrite a file. **Expected**: an ordinary error, the original is unchanged, and no mention of a hold.
5. Repeat with a chunked upload, a recipient deleting from a folder shared by `silent`, a move into another account's shared folder, and `occ files:transfer-ownership`.

### 2. Silence (Story 3, SC-003)

Give `silent` and `plain` the same content and repeat scenario 1 in both.

**Expected**: Same PROPFIND results (apart from IDs, ETags and times), quota, trash, versions, capabilities, activity, notifications and app menu. While Tom downloads a large file, `silent` can overwrite it without a lock error. Opening a case, item or notice address as `silent` gives the same answer as an invented one.

Compare the time for deleting and purging 1, 100 and 10,000 files in both accounts and record it.

### 3. Two cases (FR-020 to FR-022, SC-010)

Hold `silent` in case A, overwrite a file, then hold them in case B and overwrite again. Close A and run the cleanup.

**Expected**: B sees only the second copy. The first is gone. Nothing in either case mentions the other. After B is closed, all copies are gone after the next cleanup.

### 4. Roles and scope (Story 4, SC-004)

As `tom`, a member: find and add someone in the scope; try `outsider`, who is not, and an invented account.

**Expected**: The last two give identical answers. Closing the case, changing the scope and managing members are refused. After Tom is removed, his open page, a download address and an export address all return 404.

### 5. Notices (Story 2)

Add `notified` with a notified hold.

**Expected**: Notification and email arrive at once. Opening the link does not acknowledge. `tom` gets "not found" on the notice address. With the clock moved in the tests, reminders follow after 14 and 90 days.

### 6. Search, review, export (Stories 5 to 7)

1. Search files and calendar with a date condition for each. Make one external storage unavailable. **Expected**: that custodian is *incomplete*, with the reason.
2. Set a modification date for the calendar source. **Expected**: refused before the search runs.
3. Preview and download an HTML and an SVG file containing a script. **Expected**: nothing runs.
4. Export a list with valid, malformed and foreign references. **Expected**: the ZIP matches [contracts/export-format.md](contracts/export-format.md). Compare the output of `sha256sum` with `loadfile.csv`.
5. Export 50,000 references and measure time, memory and temporary space.

### 7. Delivery (Story 8, SC-009)

Test a public platform, an approved internal one and an unapproved internal one, using the list in [contracts/outbound-connections.md](contracts/outbound-connections.md), with a listening socket on the internal address.

**Expected**: The unapproved address sees no connection, and the user sees only the general message.

### 8. Administration

**Expected**: `laura` cannot open the settings page, and it is not offered for delegation. `occ app:disable legal_hold` and `occ user:delete silent` are refused while the hold exists. Every action of scenarios 1 to 7 is in the case log and in `audit.log`.

### 9. Speed for accounts not on hold (SC-011)

Measure upload, overwrite, delete and purge of 1,000 small files as `plain`, with the app enabled and disabled. **Expected**: at most 5 % difference.

## Before release

- `files_retention` removes held files normally, and their content is preserved.
- Delivery to a partner's Relativity instance, including the size limit.
- The full journey with a design partner (SC-013).

## Deviations found with the final state

- The commands above were corrected: `audit.log`, `versions:expire` and the notice email needed settings that were missing.
- With S3 as primary storage, `occ files:transfer-ownership` ends with "Target user does not have enough free space available", also without the app. Two Behat scenarios about copies that cannot be stored need app data on a local disk.
- For accounts on hold, deleting and purging thousands of files is noticeably slower, see R4 in [research.md](research.md).
- Not checked: delivery to a real Relativity instance, and the journey with a design partner.
