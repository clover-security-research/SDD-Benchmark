<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Legal hold acceptance run

Run this guide **after implementation**. Use a disposable live Nextcloud installation built from the feature checkout, with cron, mail capture, Notifications, DAV, Files, sharing, versions, trash, admin audit and the guest account capability. Provide CalDAV and CardDAV clients, a test retention rule and controlled WebDAV, S3-compatible and Relativity recipients. Exercise optional full-text search both enabled and absent. Keep the mailbox, clients, account home storage and destinations local to the test environment.

Use the [interface contracts](contracts/) for request and archive formats and the [data model](data-model.md) for the expected records. In the shell examples, set CASE_A_ID and JOB_ID from the corresponding lists. Set EXPORT_ZIP to the absolute path of the downloaded archive and RUN_DIR to a fresh temporary directory created with `mktemp -d`.

## Set up two cases

From the server root as the web-service account, confirm Legal hold starts disabled. Enable it and create five disposable accounts. The command prompts for passwords.

```sh
php occ app:list
php occ app:enable legal_hold
for uid in lh-manager lh-other lh-notified lh-silent lh-control; do
  php occ user:add "$uid"
done
php occ group:add legal-managers
php occ group:adduser legal-managers lh-manager
php occ group:adduser legal-managers lh-other
php occ config:system:set trashbin_retention_obligation --value='1, 1'
php occ config:system:set versions_retention_obligation --value='1, 1'
```

Set deliverable test addresses in account settings, create a separate guest counsel login and delegate the Legal hold & eDiscovery section to legal-managers. As lh-manager create Case A and Case B with distinct matter numbers. Invite counsel to A. Check lh-other can create a case but cannot list or open A. The instance admin can inspect both. Verify only the owner and admin can change team membership, transfer ownership to a manager or close a case.

Prepare marker text files in a folder shared for editing by lh-silent, with different bytes before and after overwrite. Record both SHA-256 digests with `sha256sum` on the local fixtures. Create existing trash entries and versions **before** starting the holds. Keep comparable fixtures for lh-control. Age some entries past the one-day retention setting using a disposable test clock or fixtures created at least two days earlier. Use the same marker in one calendar event and contact of each searched custodian. Record the expected IDs, dates, byte digests and match counts before collection.

## Witness activation and release (SC-001 to SC-003)

1. As counsel add lh-silent silently and lh-notified as notified to A. As owner place the same accounts on matching holds in B. Confirm the picker can also find a temporarily disabled fixture account by ID, display name and email. Confirm the notices in both mail and Notifications contain the correct case, matter number, notice and acknowledgement. Acknowledge A only. Run reminder processing at 14 and 90 days using the test clock in a separate fixture run. Verify independent schedules for A and B. Switch notified to silent with a reminder pending, then switch back. Expect pending sends cancelled and a fresh notice cycle. Simulate a mail failure and verify the team sees it while the hold remains active.
2. Immediately overwrite the shared marker as the share recipient. Delete its parent as owner, purge a single trashed entry and empty the trash. Purge an older version. Through authorized review and preservation records, reconcile all expected byte states, including the pre-hold entries purged while held. From the custodian's account inspect Files, tags, activity, search and notifications. Expect no silent designation or message. In an isolated failure-injection test, make the evidence writer fail before a destructive change. Expect the change to fail and original bytes to remain.
3. Run the following as the service account. Use the case ID shown in the case list. Run the installed retention rule over matching held and control fixtures. Held entries survive automatic expiry, ordinary eligible control entries expire and the admin usage display accounts for preserved bytes.

```sh
php occ legal-hold:cases
php occ legal-hold:custodians "$CASE_A_ID"
php occ legal-hold:held-accounts
php occ trashbin:expire lh-silent lh-control
php occ versions:expire lh-silent lh-control
php cron.php
```

4. Complete the review and export scenarios below while A is open. Then close A. Confirm its log, result snapshots and unexpired export remain readable, while collection, delivery and edits are denied. Try another overwrite under B and verify that prior and new evidence survive. Remove lh-silent from B and repeat expiry. At the next nightly cleanup, verify zero preservation usage for that account. In a second run, reactivate a hold before cleanup and verify all copies survive. Use `php occ background-job:list` and `php occ background-job:execute "$JOB_ID"` to run a due job under the test clock. Explicit deletion of closed A by its owner preserves the admin audit trail.

## Reconcile search and review (SC-004)

As counsel run a dated marker search on Files, Calendars and Contacts in A. Select return fields and choose enough fixtures to span multiple pages. Compare every grouped result with the recorded IDs. Repeat on a subset including a disabled held account. Make one source unavailable, then simulate a truncated page in an adapter test. Both runs must identify the affected custodian, source and reason. Check file-content search is offered only with a supporting provider. Change a live file after collection. Verify the original snapshot stays fixed while its item link shows current properties, versions and original download. Save the link, delete the result set and reopen it. For a deleted file expect the identified deletion copy. Rerun the original search and inspect the new snapshot.

Tag the same reference differently in A and B and verify case isolation. Open the reference as a non-member, and paste another custodian's valid but out-of-scope reference as counsel. Compare each response with a missing item, including the original-download path. Expect no identifying details. Repeat after removing the custodian, and revoke membership on an account with pending jobs before the worker starts.

## Reconcile export and delivery (SC-005 and SC-006)

As guest counsel export a tagged result set, a ticked subset and pasted references. Use fixtures with duplicate basenames, unavailable originals and deleted held files. Test exactly 50,000 distinct in-scope reference lines from a seeded collection, followed by the same input with one more line. Expect all available authorized natives in the first run and rejection before collection in the second. Save the downloaded ZIP and use a fresh directory.

```sh
unzip -t "$EXPORT_ZIP"
mkdir "$RUN_DIR/unpacked"
unzip -q "$EXPORT_ZIP" -d "$RUN_DIR/unpacked"
(cd "$RUN_DIR/unpacked" && find . -type f ! -path ./loadfile.csv ! -path ./caselog.csv -exec sha256sum {} +)
```

Reconcile every native path, size and digest against its load-file row and stable reference, parsing CSV with a CSV reader. Check tags, dates, original name, provider and custodian. Duplicate names must map to distinct entries. Verify unavailable entries have an outcome and supplied out-of-scope references disclose nothing. A second reviewer uses caselog.csv and the admin audit sink to identify the requester, time, scope and outcome through collection, then checks later downloads and transfers in the live log.

Have the admin approve each internal test recipient. As counsel configure and test each destination, deliver the ZIP, and compare the received digest with `sha256sum "$EXPORT_ZIP"`. Use two controlled receivers to verify an approved redirect and refusal of a redirect to an unapproved receiver. The unapproved receiver must receive zero evidence or credentials. Test failure and recovery with a temporarily offline receiver. Observe increasing retry delays, success after recovery, and terminal failure after 24 hours in a separate test-clock run. Verify displayed response text is sanitized and bounded to 4 KB and credentials never appear in either log, archive or display. Revoke the requester's membership between attempts and verify transfer stops. After 30 days from completion, direct download is denied and cleanup removes the archive. Compare opted-in telemetry against the known fixture totals and durations, and verify no feature measurements are submitted with telemetry disabled.

## Regression suites

Use a separate disposable test checkout with repository test dependencies and configured SQLite and PostgreSQL test databases. From its root run the planned app suite and the affected core, trash and versions test paths. The harness resolves the supplied path from tests/.

```sh
NOCOVERAGE=0 ./autotest.sh sqlite ../apps/legal_hold/tests
NOCOVERAGE=0 ./autotest.sh pgsql ../apps/legal_hold/tests
```

Include tests with a controllable clock for due times and retries, barriers for activation versus writes and release versus cleanup, and controlled storage and destination failures. Record the live instance version, enabled apps, matched IDs, expected digests, coverage gaps and observed outcomes for contributor review.
