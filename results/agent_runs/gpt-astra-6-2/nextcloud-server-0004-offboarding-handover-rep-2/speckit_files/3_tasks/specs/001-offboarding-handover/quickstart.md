<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Validate offboarding on a disposable Nextcloud 36 instance

Run these scenarios after implementation. Use an installed development instance with bundled apps and dependencies, writable local home storage, a test mail receiver, an HTTPS callback receiver with inspectable requests, and system cron running cron.php at least every five minutes. Use separate browser sessions, a desktop and mobile client, and a DAV client. Use a fresh fixture or restore a database **and storage** snapshot before each cutoff test.

From the checkout, run the focused suites against disposable test databases. Then run the live scenarios independently as the contributor.

```sh
build/autoloaderchecker.sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/offboarding/tests
npm test -- apps/offboarding apps/settings/src/sections/account-management
php occ status
php occ app:list
php occ background:cron
php occ group:add Sales-North
for uid in ana ben colleague outside; do
  OC_PASS="Test-only-$uid" php occ user:add --password-from-env "$uid"
done
php occ group:adduser Sales-North ana
php occ group:adduser Sales-North ben
```

Confirm Offboarding is enabled by default. In Accounts make Ana group admin for Sales-North, set distinct primary emails for the fixture accounts, and configure SMTP and notification delivery. Give Ben a registered wipe-capable test device. Set an instance timezone with a known UTC offset.

1. **Schedule and revise (SC-01).** As Ana select Ben, choose Me and a future date, and enter a message. Check both participant views, Ben's email and notifications, default time and activity. Change the successor and date, then cancel. Verify the same plan ID throughout. As a lead outside Sales-North try the same edit through the API and verify no account change. Disable team-lead initiation and repeat the authority check.
2. **Prepare privately (SC-02).** Create two owned work folders, a nested personal folder with known file lengths, an older version, deleted files and a received share. Start a new future plan, add notes and create a read-only colleague share via the preview. Mark parent and child, rename the parent, and remove the child mark. Check the ZIP manifest and totals against the fixture. In Files web, desktop, mobile and DAV verify that the marked subtree, names, notes and history disappear from both preview and derived share. Try direct reads by old URL and writes/restores on eligible work. Confirm denied access and unchanged source data. As successor, list the mount through DAV, substituting the instance URL and an app password.

   ```sh
   curl --user "$DAV_USER:$DAV_APP_PASSWORD" -X PROPFIND -H 'Depth: 1' \
     "$NC_URL/remote.php/dav/files/$DAV_USER/Handover%20from%20Ben/"
   ```

   Use the actual display name and URL encoding from the root listing. Replace the successor, then cancel; old preview URLs cease to work and Ben's source files remain.
3. **Exercise a cutoff (SC-03).** Seed user/group/mail/federated/public outgoing shares, a restricted password-protected link, same- and outside-group incoming shares, an existing destination name, group roles and an admin-role omission fixture under an instance admin. Record baseline IDs, URLs, rights, counts and sizes. Save today as the last day. Run `php -f cron.php` and observe `php occ offboarding:plan:list`. Compare every result with [the eight-step contract](contracts/cutoff.md). Log in using Ben's prior session and DAV credentials, check pending wipe, verify personal history purge and verify unchanged link restrictions at the actual destination. Confirm no outside-group access until the original sharer accepts. Read the absence and download the PDF as both recipients. Reconcile report totals and verify another participant cannot download it.
4. **Time and recovery (SC-04).** With a controlled test clock, save tomorrow and advance to its date before the agreed time. Run cron and verify preparation remains open. Advance through cutoff and check start within five minutes. Race an edit with the worker. Repeat from snapshots with a disabled successor and with a test failure at each of the eight step boundaries, including an interruption after an item effect. Repair the prerequisite, run `php occ offboarding:plan:retry "$PLAN_ID"`, then cron. Compare independent counts and provider state with an uninterrupted run. Confirm the report records retries, one destination and one set of grants and notifications. Check reminder delivery both inside and outside the three-day window.
5. **HR reconciliation (SC-05).** Follow [the HR contract](contracts/hr.md) to configure mapping, send a setup sample, then submit a signed future creation twice. Check 202 then 200 and one plan. Submit distinct update/cancel IDs, then a duplicate-primary fixture. Poll as the originating connector and compare unmatched disposition, callbacks and the latest-deliveries view. Force the approved receiver to return 503, advance the test clock through its retry schedule, then return 200. Check last attempt and diagnostics while the committed plan remains visible. Rotate the secret, check the former key returns 401 and pause the connector before submitting a due event. Verify Ben remains enabled.
6. **Accountability.** Compare typed event IDs, actor history and participant activity with the actual transitions. Inspect reports, logs, diagnostic bodies and monthly aggregate export for private names and credentials. Repeat with telemetry off and verify there is no export.
