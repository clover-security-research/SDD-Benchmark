<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Validate service accounts on Nextcloud 36

Use this guide after implementation, on a disposable instance containing synthetic files. Arrange an instance admin, a delegated Service accounts admin, manager Tomasz, a Hall 3 group administrator, two ordinary recipients, a trusted test copier and an approved test HTTPS receiver. Enable cron, Activity, notifications, audit and a test mailbox. Use separate clients for human sessions and service credentials. The proposed API paths and roles are in [the interface contract](contracts/interfaces.md).

## Prepare

From the checkout root, with the development dependencies and a configured test instance available:

~~~sh
php occ status
php occ app:enable activity notifications admin_audit
php occ background:cron
php occ user:add tomasz
php occ group:add hall3
php occ user:add warehouse-backup
~~~

Create a file, a direct share, Hall 3 membership and two working app passwords for warehouse-backup. Record DAV results for both before conversion. In the admin settings delegate only the new section to the delegated admin. Set manager eligibility to a group containing Tomasz. Give Tomasz ordinary membership grant authority for Hall 3. Set a test base URL and use curl's password prompt to avoid putting secrets in shell history:

~~~sh
export NC_URL=https://cloud.example.test
curl -u warehouse-backup -X PROPFIND -H 'Depth: 0' \
  "$NC_URL/remote.php/dav/files/warehouse-backup/"
~~~

## Partner walkthrough

1. **Ownership and access.** As the delegate create Warehouse scanners with Tomasz, then open Tomasz's notification and personal settings. Verify badge, description and type filter and share a folder directly to the account. Share another folder only to Hall 3. Grant and remove Hall 3 membership and check the group-only folder with a permitted Files scope on each change. Attempt a group lacking grant authority and verify membership stays unchanged. Issue two named tokens, use one on DAV, inspect the usage/IP and revoke it. Repeat DAV with both tokens. Only the surviving token should work. Record administrator interventions after setup (target zero).
2. **Migration.** Run the proposed command below. Replay both pre-conversion DAV calls unchanged, inspect scope and expiry, then try the old password, an existing browser session, a reset link and Login Flow v2. Expect both app passwords to retain their former access and interactive paths to fail. With the test clock seven days before expiry, run the reminder job twice and check one in-app and one email notice per manager. Renew from now, then self-rotate a client through the existing endpoint. Check the scope and independent review deadline. Advance beyond review and confirm a manager must review before access resumes. Disable the account and verify zero successful DAV requests.

   ~~~sh
   php occ service-account:convert warehouse-backup --manager=tomasz --description='Warehouse backup'
   php -f cron.php
   ~~~

3. **Pairing.** Print a two-place sheet. Supply the URL, UID and six-digit code to three named clients concurrently from one address; POST /pair as documented. Check exactly two distinct working credentials, matching device names and two occupied places. With another code submit five wrong guesses across clients. Check one exhaustion notice, replace in one action and verify the old sheet fails. Repeat after seven days. Time ready-to-enrolled (target under one minute) and separately record the median creation-to-first-pair interval.
4. **Fleet.** Approve a test receiver and assign authority to one integration. Test delivery and inspect the sample. Attempt a destination change with the other token and check denial. Use a controllable test clock and job runner to reach day 30. Make the receiver return 503, inspect sanitized history and try the old token before expiry. Restore 204 on retry, verify the replacement works and the old token fails immediately. Test an approved LAN endpoint, allowed and unapproved redirects, timeout and response truncation/redaction. Repeat through 24 hours of failure, then recover. Replace the receiver, revoke, delete or turn off delivery mid-retry in separate runs and check no stale send or restored credential. Record manual secret entries (target zero).
5. **Ward.** As a recipient select a folder in Files containing six synthetic files. Enable scan delivery for one group and use the trusted copier to verify the person and select by badge. Upload a seventh file, inspect recipient Activity for the copier identity, view five recent thumbnails and print one file again. Switch people and retry the old handle and file ID. Try an outside-group user, ambiguous badge and missing proof. Each personal endpoint must deny access. Test duplicate filenames, a moved file, a renamed custom folder and default /Scans creation. Check original file contents survive collisions.
6. **Operations.** Delete Tomasz and remove remaining manager-group membership. Check instance and delegated admin orphan notices. Verify reassignment restores oversight. Toggle feature enablement and confirm records persist while use is suspended. Compare the admin report with fixture counts: accounts by origin, tokens per account and origin (including unknown migrated history), acknowledged deliveries divided by attempts, automatically rotated tokens divided by rotated tokens, median pairing delay, daily completed scans and print requests. Use distinct logical tokens within the report window for the rotation fraction; show an empty denominator as unavailable. Exclude sample deliveries. Reconcile Activity and audit events with FR-024 and check that neither includes codes or secrets.

## Implementation checks

Run scoped PHPUnit suites using the repository harness, for example:

~~~sh
NOCOVERAGE=0 ./autotest.sh sqlite lib/Authentication/Token
NOCOVERAGE=0 ./autotest.sh pgsql lib/Authentication/Token
npm test -- apps/settings/src/sections/authtokens
bash build/autoloaderchecker.sh
~~~

Run the new service-account unit, Vue and Behat scenarios alongside those existing suites. Include policy defaults on upgrade, migration rollback, interleaved code success/failure, stale worker recovery and retries after lost acknowledgment. Use injected clocks in automated tests. Run the partner walkthrough on a live instance and record outcomes before submission.

## Disposable instance observations

These measurements use synthetic clients and files. Contributor observation and timing are outstanding.

| Criterion | Observation |
| --- | --- |
| SC-001 | After delegated setup, the manager granted and removed the eligible group, issued scoped credentials, inspected last-use metadata and revoked one credential. DAV returned 401 for the revoked credential and 207 for the spare. The direct and Hall 3 shares both returned HTTP 200 before group removal. Afterwards the direct share returned 200 and the group-only share returned 404. |
| SC-002 | A ready client exchanged a valid sheet in 0.559 seconds. The measured median sheet-creation-to-first-exchange interval was 0 seconds at one-second resolution. Three concurrent clients competed for two places on SQLite and PostgreSQL. Two succeeded on each backend. |
| SC-003 | Both original backup credentials returned DAV 207 after conversion. The former interactive password returned 401. Both credentials returned 401 after disablement. A separate database test imported 1,001 provider tokens on each backend. Two expiry-job runs on a credential due within seven days produced one email and one in-app reminder. |
| SC-004 | The TLS receiver returned 503 then 204. In the isolated reporting interval, one of two attempts was acknowledged and one of one rotated logical tokens rotated automatically. The receiver required zero manual secret entries. |
| SC-005 | Seven same-name uploads preserved separate files. The copier listed five, retrieved a PNG preview and printed bytes matching the selected file. Revoked selection returned 404. The isolated UTC report counted seven completed scans and one print. Human recognition of a referral remains to be observed. |
| SC-006 | The report tests exercised windowed counts, pairing delay and rotation fractions. The SQLite report matched a separate inventory of two new accounts with two active manually issued credentials and three paired credentials. On PostgreSQL the report matched one converted backup account with zero active credentials after disablement. With Activity, Notifications and admin_audit enabled in the disposable fixture, two orphan checks produced one notification each for the instance admin and delegated section admin. Reassignment cleared the orphan marker. With the release-36 Activity app, credential issuance produced one Activity entry each for the manager and the account. Both entries contained only the account identifier in the subject parameters. The notifications check used the fixture image’s bundled Notifications app. |

The release build passed. The PostgreSQL regression run passed 400 PHPUnit tests with 3,235 assertions. Seven focused Vue tests passed. All five Behat scenarios (24 steps) passed on both SQLite and PostgreSQL. The contributor walkthrough in T047 remains open.
