# Quickstart: Validating Legal Hold and eDiscovery

Scenarios that prove the feature works end to end. Details of formats and endpoints are in [contracts/](contracts/), the tables in [data-model.md](data-model.md).

## Prerequisites

- PHP 8.3+, Composer, Node 24, and the submodule: `git submodule update --init`
- A running instance with cron as background job mode, a mail catcher (such as Mailpit) and the `notifications` app
- For guests: the `guests` app, with `legalhold` on its list of permitted apps
- For the full matrix: PostgreSQL, Redis, an S3 server (such as MinIO) as primary storage and as destination, and two web servers sharing one database

```bash
npm ci && npm run build
php occ app:enable legalhold admin_audit
export OC_PASS='<a strong password>'
for u in laura tom priya jdoe control; do php occ user:add --password-from-env "$u"; done
php occ group:add ediscovery && php occ group:adduser ediscovery laura
```

As an instance admin, delegate *Legal hold & eDiscovery* to `ediscovery` under *Administration settings → Administration privileges*. Restart long-running workers after enabling the app.

## Automated checks

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/legalhold/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/legalhold/tests
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_trashbin/tests
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_versions/tests
NOCOVERAGE=0 ./autotest.sh sqlite apps/dav/tests/unit/Search
cd build/integration && ./run.sh legalhold_features && cd -
npm run test -- apps/legalhold
npx playwright test tests/playwright/e2e/legalhold
composer run cs:check && composer run psalm && composer run openapi && build/autoloaderchecker.sh
```

Expected: all pass, and the last two leave no uncommitted changes.

## Scenarios

### 1. Preservation (US1, SC-001, SC-006)

1. As Laura, open a case (scope: all accounts) and add `jdoe`. Wait for *On hold*.
2. As jdoe through WebDAV: overwrite `a.txt`, delete `b.txt`, delete `b.txt` from *Deleted files*, delete the folder `c/` with `X-NC-Skip-Trashbin: true`, move `d.txt` into a share received from Tom, and delete a version of `a.txt`.
3. Repeat step 2 with a second case holding jdoe, then close the first.
4. Remove the last hold and run the cleanup job: `php occ background-job:list --class='OCA\LegalHold\BackgroundJob\CleanUpJob'`, then `php occ background-job:execute --force-execute <id>`.

**Expected**: after step 2 every earlier content opens from the case with a matching checksum. After step 3 the second case still opens its own copies and does not see those made only for the first. After step 4 `occ legalhold:accounts` lists nothing and no files remain in the app data folder `legalhold/blobs`.

### 2. Placing a hold during an operation (FR-014)

With two web servers, start a slow upload that replaces a file directly on object storage, then add the custodian.

**Expected**: the case shows *Placing hold…* until the upload ends, then *On hold*. Files deleted meanwhile are preserved.

### 3. Failure to preserve (FR-018)

Make the app data folder read-only and overwrite a file as jdoe.

**Expected**: 503 without mention of a hold, the file unchanged, a notification to instance admins.

### 4. Notices (US2)

Add `jdoe` as notified; try to acknowledge as `control`; acknowledge as jdoe; move the clock by 14 and 90 days in the integration test.

**Expected**: one notification and one email within 5 minutes; 404 for `control`; reminders as in FR-027.

### 5. Silence (US3, SC-004)

Give `jdoe` and `control` identical files. Hold jdoe silently. Perform the same actions as both, let items expire, and have Tom open, preview, download and export jdoe's items, including a preserved copy.

**Expected**: no difference between the two accounts in WebDAV `PROPFIND` (all properties), activity, notifications, email, tags, quota, *Deleted files*, versions, previews, capabilities, `/apps/legalhold` and its API. Compare deletion times for a 5 GB folder.

### 6. Access (US1, US4, SC-005)

Run the authorisation table in [rest-api.md](contracts/rest-api.md#authorisation) for every route as owner, member, former member, other manager, instance admin, custodian and outsider, each with foreign case, object and copy IDs.

**Expected**: identical 404 answers; no item of a non-custodian by editing a reference; entries in the admin audit log.

### 7. Search (US4, SC-007)

Search *Files* and *Calendar* for jdoe with a word that is only on the second line of an event description, then with a modification date for *Calendar*, then with *content* while preserved copies exist, then with a calendar backend that fails.

**Expected**: found; refused before running, naming source and property; *incomplete* with reason; *incomplete* with reason.

### 8. Export (US5, SC-008)

Export tagged items including a file named `=1+1.csv`, two files whose names differ only in case, and a pasted list with an account that is not a custodian. Unpack and compare the `sha256` column with `sha256sum`. Then try 50,001 references.

**Expected**: as in [export-package.md](contracts/export-package.md); foreign and unknown references are reported alike; 422 for the long list.

### 9. Delivery (US6, SC-009)

Use a test server that redirects to `169.254.169.254`, to `127.0.0.1` and to an unapproved internal address, a DNS name that changes from a public to an internal address between two lookups, and `allow_local_remote_servers` set to `true`. Then approve the MinIO address and deliver.

**Expected**: the internal servers' logs show no request; only *"This address is not approved"* is shown. The approved delivery succeeds. With MinIO stopped, attempts are repeated with increasing delays; closing the case stops them.

### 10. Closing, log and disabling (US7, US8, SC-010)

Close the case, open the log, and run `php occ app:disable legalhold` while another case has a hold.

**Expected**: every action of scenarios 1–9 is in the log; items no longer open, results and tags do; the app stays enabled and prints a warning.

### 11. Speed for accounts without holds (SC-011)

Time 1,000 uploads that overwrite and 1,000 deletions, five runs each with the app enabled and disabled, on PostgreSQL with Redis and on PostgreSQL with database locking.

**Expected**: median increase below 5 % in both setups.
