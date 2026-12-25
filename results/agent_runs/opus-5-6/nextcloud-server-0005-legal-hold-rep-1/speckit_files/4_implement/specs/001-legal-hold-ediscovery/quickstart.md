# Quickstart: Validating Legal Hold and eDiscovery

Scenarios that prove the feature works end to end. Details: [data model](data-model.md), [contracts](contracts/).

## Prerequisites

- PHP 8.3 or later with the extensions from `composer.json`, Composer 2.9.2 or later, Node.js as in `package.json`, Docker for Playwright
- `git submodule update --init` (`3rdparty` is empty in a fresh checkout)
- An installed instance with cron running, `files_trashbin`, `files_versions` and `admin_audit` enabled, the `notifications` app, and a mail catcher

## Setup

```bash
npm ci && npm run build
occ app:enable legal_hold
occ group:add legal
for u in laura priya jdoe asmith; do OC_PASS="Test-$u-2026" occ user:add --password-from-env "$u"; done
occ group:adduser legal laura
```

As instance admin, open *Administration settings → Legal hold* and give the group `legal` the eDiscovery right. Run background jobs at once with `php cron.php`.

## Automated tests

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/legal_hold/tests
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_trashbin/tests
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_versions/tests
NOCOVERAGE=0 ./autotest.sh sqlite apps/dav/tests/unit
npm run test
npx playwright test tests/playwright/e2e/legal_hold
build/autoloaderchecker.sh && build/openapi-checker.sh && composer run psalm
```

Run the preservation tests with local storage, S3 primary storage, server-side encryption (master key), and both Redis and database locking.

## Scenarios

### 1. Preservation (US1; SC-001, SC-006, SC-007)

1. As `laura`, open case A and add `jdoe` as *silent*. Expect the state *active*.
2. As `jdoe`, remove content in every way: delete, overwrite, `X-NC-Skip-Trashbin: true`, empty the trash, delete a version, restore a version, move to external storage, delete as share recipient, `occ files:delete`, `occ trashbin:cleanup jdoe`, `occ versions:cleanup jdoe`, `occ files:transfer-ownership`.
3. Expect after each: a preserved copy with the right reason and matching SHA-256, and no error for `jdoe`.
4. Add `jdoe` to case B, close case A, run the cleanup. Expect copies made since B was opened to remain, earlier ones to be gone.
5. Close case B, run the cleanup. Expect `occ legal_hold:accounts` to show nothing and no content left in app data.

**Race**: While a script deletes files of `jdoe` in parallel from two web servers, place the hold. Expect every file whose deletion began after the confirmation to have a copy. Repeat with a database replica that lags by 10 seconds.

**Failure**: Make app data read-only and delete a file as `jdoe`. Expect the file to remain, the general error, and an alert to instance admins.

**Bypasses**: Expect a refusal for `occ app:disable legal_hold`, `occ user:delete jdoe` (also in maintenance mode), and `occ files:object:delete` on an object of `jdoe`. As group admin, the refusal must not mention a hold.

### 2. Notices and silence (US2; SC-003, SC-004)

1. Add `asmith` as *notified*. Expect notification and email within 5 minutes. Opening the email link alone must not acknowledge.
2. As another account, acknowledge that notice. Expect 404.
3. Compare silently held `jdoe` with an account not on hold: web, WebDAV `PROPFIND`, OCS, quota, trash, versions, activity, notifications, tags, settings. Expect no difference, also after a reviewer opened, previewed and downloaded files.
4. Set `trashbin_retention_obligation` to a short time and run expiry. Expect trash of `asmith` to stay and trash of `jdoe` to expire with copies made.
5. Add silently held `jdoe` to a notified case. Expect the notice to show only the new date.

### 3. Team and range (US3; SC-005)

1. Add `priya` as member with the range set to one group. Expect accounts outside it and unknown accounts to get identical answers.
2. Request someone else's case, a random case ID and an export of another case. Expect identical 404 answers.
3. Remove `priya` while a page is open. Expect the next request to fail.

### 4. Search and review (US4, US5; SC-008)

1. Search files and calendars, including a weekly meeting that began before the date range. Expect it in the results.
2. Break one source at a time: failed external storage, unscanned external storage, damaged calendar object, stopped full-text index. Expect *incomplete* with a reason, and the readable items listed.
3. Open references to an existing file, a deleted file, a calendar item with colons, and an item of a person outside the case. Expect the first three to open and the last to be refused and logged.
4. Open an HTML and an SVG file containing scripts. Expect nothing to run.

### 5. Export and delivery (US6, US7; SC-009, SC-010)

1. Export a mixed list including `../` names, `=HYPERLINK(...)` as file name, and names that differ only in case. Expect included plus not included items to equal the request, `sha256sum` to match the load file, and nothing outside the export folder.
2. Export 50,000 references; expect success. With 50,001 expect a refusal.
3. Deliver to a WebDAV server and an S3 server. Capture traffic and try as destination or redirect target: private, loopback and link-local addresses, IPv6 and decimal notations, a host with one public and one private address, a host that changes its address between requests. Expect no connection, also with `allow_local_remote_servers` enabled and behind a proxy.
4. Approve one internal platform. Expect exactly that host and port to work.
5. Make the test server return the credentials in its answer. Expect them to be masked.

### 6. Closing (US8)

Close the case while a search, an export and a delivery are running. Expect all to stop, live items to be refused, and the log and finished exports to stay readable. Compare the case log with `audit.log`.

## Performance (SC-011, SC-004)

With the app enabled and an account **not** on hold, measure 1,000 uploads, overwrites and deletes of 10 KB files over WebDAV, with Redis and with database locking, against the app disabled. Limit: 5 percent.
For a held account, record the time to delete folders of 100 MB, 1 GB and 10 GB. There is no fixed limit; the values decide whether the open point on large deletions needs work before release.
