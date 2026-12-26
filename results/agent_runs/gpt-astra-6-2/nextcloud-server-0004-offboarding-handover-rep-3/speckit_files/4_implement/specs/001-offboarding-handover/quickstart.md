<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Validate a handover on Nextcloud 36

Use a disposable instance with the implementation installed, working background jobs, a mail capture inbox, Notifications, Activity, Files versions/trash, DAV and sharing providers. Use a second federated instance for federated shares, an approved callback recorder and a registered mobile or desktop device. Set the instance timezone and run cron at least every five minutes. Run commands from the server root as the web-server account.

```sh
php occ status
php occ app:list
php occ background:cron
php occ group:add faculty
for u in ana ben colleague outsider; do
  OC_PASS="fixture-${u}-only" php occ user:add --password-from-env "$u"
done
php occ group:adduser faculty ana
php occ group:adduser faculty ben
php occ offboarding:list
php occ offboarding:connector:list
```

Give Ana group administration for faculty in Accounts. Set unique primary emails for the test accounts and retain a separate instance admin. Record file identities, sizes, share URLs, recipients, expiry, access conditions and group assignments before starting. Use a fresh fixture or restored snapshot for each destructive scenario.

1. **Schedule and cancel (US1).** Sign in as Ana, start Ben's departure for next week and choose “Me”. Verify cutoff defaults to 18:00 instance time. Check Ben's inbox, Activity and My offboarding, and Ana's successor notice. Change successor to colleague, verify old preview access is revoked, then cancel. Verify Ben can log in and owns the original files. Replay a manager update against an unmanaged leaver and a stale revision and verify an unchanged plan and account. Race two creates for Ben and check one open ID. For SC-001, observe ten eligible leads doing the initial scheduling exercise and count first-attempt successes (target at least nine).
2. **Prepare and inspect (US2).** Create work/pipeline.txt with two revisions, a deleted work file and a personal subtree with known byte totals and a deleted child. Add notes, mark nested folders, rename the parent and unmark the child. Download Ben's ZIP and inspect its entries and hashes. Each current personal file must appear once. As successor, locate the live file, note, older revision and deleted work on clients supporting those views. Issue DAV PROPFIND and GET at the mount and use each client's normal Files view. Attempt upload, delete and restore and verify the source stays intact. Grant a colleague one work subtree, mark its parent personal and repeat listing and direct reads via the grant. Verify immediate denial, aggregate-only disclosure, and that independent ordinary shares retain their original rights. Check the reminder once with a controlled clock at minus three days and once by creating inside that window.
3. **Run cutoff (US3).** Create outgoing user, group, mail, federated and password-protected expiring public links, plus incoming shares from faculty and outsider. Give Ben group-admin duties. Create a destination name collision and register a device with an app password. Schedule a future cutoff close to now, run `php -f cron.php` at its due time and inspect `php occ offboarding:list`. Record elapsed time to executing (target ≤5 minutes). In a separate fixture, save today's date and verify immediate claim. Check disabled login/session/remembered login, denied DAV credentials and device wipe request. Confirm all marked data is absent even from trash and versions. Compare destination bytes, links and permissions to the original inventory, submit through an existing upload link, and confirm both colliding folders survive. Check incoming same-group transfer, outsider approval with one action and duplicate approval, retained leaver memberships and admin exclusion. Send a message through the configured absence-aware channel. Compare creator/successor email, notification and PDF totals to fixture counts, changes and step results.
4. **Recover (US3).** Exhaust successor quota before transfer, run cutoff and verify failure at step three. Attempt cancellation and retry as a team lead. Both must fail. Raise quota as admin, run `php occ offboarding:retry <planId>` with the reported ID and run cron again. Verify one destination, one effect per manifest item, linked attempts and accurate report totals. Repeat in integration tests with a worker killed between move and checkpoint, and with a newly disabled successor. Confirm no data or roles are granted to an ineligible successor.
5. **Exercise HR (US4).** Create a Setup connector, check one-time secret display and submit an unsigned mapping sample. Verify no real plan. Approve a pilot for a test account. Submit signed create, update and cancel per the [interface contract](contracts/interfaces.md), redeliver each exact event and compare 202/200 responses, plan IDs and delivery records. Repeat with duplicate primary addresses, unknown cancellation and a delayed update after terminal status. Test wrong secret, stale timestamp and cross-connector polling. Rotate a Live secret, verify the old one fails, then pause and verify new processing stops. Configure the recorder to fail, then succeed, and use a controlled job clock to verify the retry series and 24-hour limit. Compare callback fields to polls and inspect redaction and response truncation. Verify an approved on-premises target works and an unapproved redirect receives no request.
6. **Observe.** Inspect audit and Activity with each role. Check that typed events correlate with committed plan transitions. With telemetry disabled, run a handover and verify no contribution. Enable it for a known mix of manual/HR plans, failures and preview opens and compare all five monthly aggregates to the fixture.

Run the targeted PHP suite on both supported test databases below and run the repository autoloader check after adding PHP files. Include Files transfer, absence, share-provider, browser and DAV regression suites for changed components. Human contributors repeat the live scenarios before submission.

```sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/offboarding/tests
build/autoloaderchecker.sh
```

### Implementation verification, 2026-12-26

The disposable Nextcloud installation passed the scheduling Behat feature (five scenarios, 35 steps) and the preview feature (one scenario, 14 steps). The preview exercise used separate owner, successor and colleague accounts. Both delegated DAV views lost access after the owner marked the folder. The owner downloaded the selected content as a ZIP.

The Chromium Accounts-to-personal-settings scheduling and cancellation test passed. The production Vite build and both PlanForm Vitest cases passed. The offboarding PHP suite passed against SQLite and PostgreSQL (20 tests, 81 assertions on each). The provisioning controller suite passed 180 tests with 1,741 assertions.

The ten-lead usability trial, historical Files views, cutoff and recovery, HR delivery and telemetry exercises are outstanding. These results do not establish SC-001–005.
