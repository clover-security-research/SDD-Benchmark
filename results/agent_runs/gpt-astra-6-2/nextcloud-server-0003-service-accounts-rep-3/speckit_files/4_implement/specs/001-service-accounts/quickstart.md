<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Live validation after implementation

Use a disposable Nextcloud 36 instance over HTTPS with cron, working mail capture, Activity, Notifications, files_sharing and admin_audit enabled. Prepare a second instance upgraded from a supported prior version with an existing local backup user, file, share, interactive session and two working app passwords. Keep credentials out of shell history, screenshots and test reports. Run commands from the checkout root as the instance owner.

```sh
php occ status
php occ app:list
php occ group:add warehouse
php occ user:add lead
php occ group:adduser warehouse lead
php occ background:cron
```

Create a second manager, unrelated human, delegated Service accounts admin, folder owner and two ward users through Accounts. Configure one eligible manager group, one membership the lead may administer, one forbidden group, a recipient audience, and an admin-approved test HTTPS receiver with selectable response status and request history. Use the [interfaces](contracts/interfaces.md) and [state model](data-model.md) for payloads and deadlines.

1. **Ownership.** As delegated admin create Warehouse scanners with lead as named manager. Check notice, Service filter and Personal listing. As unrelated user find the ordinary user sharee with description and Service badge, share a folder, then try listing its tokens (denied). As lead verify the direct share, grant and remove the permitted group; use DAV to check group-only access appears and disappears. Try the forbidden and admin groups. Remove the last manager, observe both admin audiences notified and reassign through delegation.
2. **Migration and scopes.** Before conversion record file contents, shares and DAV responses for both old credentials. Run `php occ user:convert-to-service backup --manager=lead`. Repeat the reads with the same secrets and compare file content and ID. Verify legacy inventory, expiry and unavailable fields. Try existing browser session, password login, reset and Login Flow v2 approval (all denied). Give backup ordinary write access to a test folder; issue a token with `files:files:read` and `files:dav:read`. With curl prompting for that token, run the commands below. Expect GET 200 and PUT 403 with no created file. Repeat with a writable token lacking folder permissions and confirm the ordinary ACL still applies.
   
   ```sh
   curl --user backup --include "$BASE/remote.php/dav/files/backup/test/source.txt"
   curl --user backup --include --upload-file sample.txt "$BASE/remote.php/dav/files/backup/test/new.txt"
   ```

   Set BASE to the instance HTTPS root and create a local sample.txt first. Inspect last use/IP, rotate through the existing app-password operation, and check the old secret stops while the sibling works. Use a controlled clock in integration tests to cross the seven-day reminder and review deadline; verify mail and in-product notice once, rotation preserves review, human renewal resets both clocks and revocation takes effect on the next request.
3. **Concurrent pairing.** Print a two-place code. Time from first entry to confirmation. With ACCOUNT, BASE and CODE set in a private shell, submit three requests together from one address. The files below contain test secrets; use a private temporary directory and remove it after testing.
   
   ```sh
   umask 077
   results=$(mktemp -d)
   for device in scanner-a scanner-b scanner-c; do
     curl -sS -H 'OCS-APIRequest: true' --data-urlencode "account=$ACCOUNT" \
       --data-urlencode "code=$CODE" --data-urlencode "deviceName=$device" \
       "$BASE/ocs/v2.php/core/service-accounts/pair?format=json" > "$results/$device.json" &
   done
   wait
   ```

   Verify exactly two distinct working credentials in the inventory and one refusal. Revoke one device and retry both. Issue a new code, enter five incorrect values across devices, then the correct value. Expect one exhaustion notice, no additional token and immediate replacement from Personal settings. Race a fifth failure against a correct attempt and assert one serializable outcome. Confirm replaced and seven-day-old codes fail.
4. **Handover.** Register the approved receiver as an authorized integration, send a sample and check it contains no credential. In clock-controlled integration fixtures advance 30 days and run the job; on a live due fixture run `php -f cron.php`. Have the receiver return 503, then 204. Verify retries carry the same delivery ID/secret, old access continues within its deadlines, and only the acknowledged replacement works afterward. Exercise an approved LAN endpoint, unapproved redirect, fourth redirect, timeout, redaction and 24-hour outage. Verify attempt history, manager notice, discarded replacement and original expiry. Repeat with disable, revoke, expiry and deletion during retry; no late acknowledgement restores access. Disable instance delivery and verify the receiver sees zero test and automatic calls. Repeat across the 140-device trial.
5. **Ward scan.** Select different folders in Files settings for the two people; set private badges. Enable the copier for one group. Deliver to a username and to a badge, repeat a filename, and verify both documents and recipient Activity. Verify default /Scans creation on first successful delivery for a user without a preference. Upload six files with distinct mtimes. Approve the named device from the recipient’s personal session: newest five, correct thumbnails and selected reprint bytes. Try a different device, another person’s file, an outside-folder ID and an ended session. Remove audience membership or disable scanning before each operation and verify denial including metadata. Try ambiguous badge, missing folder and exhausted quota; no alternate delivery.
6. **Operations.** Compare local counters with known fixture totals, ensure samples do not affect handover success, inspect secret-free audit and verify daily scan/reprint counts. Disable the service feature, retry working credentials and confirm no device operation succeeds. Restore policy, delete one account as instance admin and check standard file deletion and removal of all account-specific service records. Delegated admins cannot delete. Have a warehouse lead and ward participant complete their flows unaided; record installer time (target under one minute) and beta cohort outcomes beside SC-001–006.

Run focused and broader regression suites on a **separate disposable test database**. Example commands after adding the planned core test directory:

```sh
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/ServiceAccounts
NOCOVERAGE=0 ./autotest.sh pgsql tests/lib/ServiceAccounts
npm test
npm run playwright
bash build/autoloaderchecker.sh
```

Include touched existing authentication, DAV, sharing and settings suites and exercise authorization through UI and direct requests. The human contributor repeats live scenarios before submission.

## Disposable-instance results

| Criterion | Observed outcome |
|---|---|
| SC-001 | Automated manager tests exercised the account detail, direct shares and group permissions. An unaided warehouse lead has yet to repeat the workflow. |
| SC-002 | Three simultaneous requests against a two-place sheet issued two independent credentials and refused the third. Chromium verified the printable sheet. The under-one-minute target requires a timed installer trial. |
| SC-003 | On a seeded instance upgraded from 35 to 36, both legacy app passwords appeared in inventory. The preserved DAV file had the same bytes, file ID, permissions and share ID. The disable endpoint returned HTTP 200. Both legacy credentials and two paired credentials subsequently returned HTTP 401. A separate master-key encrypted fixture returned the original bytes using the original app password after conversion. |
| SC-004 | A pinned HTTPS receiver handled 140 distinct deliveries. On the final run, all 77 acknowledged replacements retired the original credential. The remaining 63 reached the simulated 24-hour cutoff, retained the original credential and discarded the pending replacement. Each produced a distinct manager notice. |
| SC-005 | In Chromium, the recipient confirmed a named copier. Its bound session fetched an image preview and reprinted the original PNG bytes. A second device was denied and ending the session removed access. The unaided ward-participant trial remains open. |
| SC-006 | With a 90-day deadline, self-rotation preserved the review date. One reminder and one email were queued. A local SMTP sink also captured the review email. Authentication and self-rotation failed at the cutoff, and human-authorized renewal restored access. |

The first upgrade test database was reset by the unit-test harness. The migration observations above come from a newly seeded, dedicated upgrade instance. Keep the live acceptance database separate from both unit-test databases.

The focused and touched PHP suites passed with 292 tests and 1,685 assertions on each of SQLite and PostgreSQL through `autotest.sh`. Seven HTTP integration scenarios passed, including the race between a fifth incorrect code and a correct redemption. Three Chromium journeys covered pairing and print layout, HTTPS sample delivery and history, and confirmed preview and reprint. The Settings Vitest suite, production frontend build, PHP syntax checks and autoloader check passed.
