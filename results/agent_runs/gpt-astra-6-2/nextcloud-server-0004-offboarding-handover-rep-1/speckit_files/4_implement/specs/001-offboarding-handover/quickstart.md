<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Validate a handover on a disposable Nextcloud 36 instance

Run after implementation. Use a disposable database, storage and test mailboxes. Cutoff permanently deletes the selected personal trees. Install the checkout's dependencies, build the frontend, configure system cron at least every five minutes and enable the mailbox vacation-rule adapter, SMTP capture, notifications and Activity. Use a real registered test device for the wipe handshake. In an isolated test checkout run:

```sh
npm ci
npm run build
bash build/autoloaderchecker.sh
NOCOVERAGE=0 ./autotest.sh sqlite ../apps/offboarding/tests
NOCOVERAGE=0 ./autotest.sh pgsql ../apps/offboarding/tests
```

Run the app suite plus regression suites for the DAV absence service, ownership transfer, trash, remote wipe and share providers. Exercise concurrent creates, deadline/revision races, crash boundaries and duplicate callback workers on PostgreSQL. Use a controllable clock and injected service failures in integration tests.

The mailbox adapter uses JMAP VacationResponse. Set the following in the test instance’s system configuration. The endpoint is the JMAP API URL. Use the mailbox provider’s account ID for each Nextcloud UID and a token authorised to manage the corresponding vacation responses.

```php
'offboarding_mailbox' => [
    'endpoint' => 'https://mail.example.test/jmap',
    'token' => getenv('NEXTCLOUD_JMAP_TOKEN'),
    'accounts' => ['ben' => 'mailbox-account-id'],
],
```

Step 7 sets the DAV absence and reads back the JMAP rule before allowing reporting to proceed. For SC-003, verify the reply from a separate mailbox. The integration suite uses a JMAP test response and simulated delivery receipts.

On the separate live test instance run occ as its web server user:

```sh
php occ status
php occ app:list
php occ background:cron
php occ group:add departure-test
php occ user:add ben
php occ user:add ana
php occ group:adduser departure-test ben
php occ group:adduser departure-test ana
php occ offboarding:plans:list
```

1. **Schedule (SC-001).** Assign Ana as group admin in Accounts. Add an out-of-scope lead, alternate successor, colleague and outside sharer. Give accounts distinct primary email addresses. Schedule Ben for a future date as Ana, select Me and enter a message. Verify Ben's email/notification, both participant views and Activity. Try the same plan as the other lead. Change successor and verify the former mount and grants close; switch back. Exercise the team-lead toggle and a separate delegated Offboarding admin.
2. **Privacy (SC-002, SC-006).** As Ben create Work with nested personal folders and notes, rename a marked subtree, create a file version and delete a file. As Ana read Work over browser, desktop, mobile and DAV; share Work read-only with the colleague. Mark a child after sharing and revisit by listing, old URL, ID, search, thumbnail, trash and version history. Expect zero personal names, notes or readable bytes for either viewer. Reject write/restore. Unmark a parent while retaining a child mark. Download Ben's ZIP and run `unzip -l personal.zip`; compare each path once to the expected union. Cancel and verify Ben retains his files, old links close and the account still works.
3. **Cutoff (SC-003, SC-004).** Schedule a new plan. Inventory owned file bytes, versions, personal totals, recipients, share URLs, passwords, expiry, group roles and incoming owners. Seed a colliding destination and a restricted admin assignment. Retain a web session, app password and remembered login. Observe a future cutoff using scheduled cron; compare audit start time to the saved instant (≤5 minutes). Separately save today's date before 18:00 and verify immediate claim. Check every credential and the registered device's wipe request. Reconcile both destination folders, all five outgoing share types and shared URLs against the inventory. Only same-group eligible incoming shares transfer automatically. Accept an outside owner's request twice and verify one grant.
4. **Recovery and report.** In a second departure, make the successor ineligible before transfer. Verify failed step, frozen plan, closed preview and no new access. Restore eligibility; as an authorised operator run `php occ offboarding:retry "$PLAN_ID"` and `php -f cron.php`. Compare receipts, groups, file counts and bytes, personal deletion totals, restricted assignments and retries in PDF, notification, email and audit. Crash/restart after each externally visible item effect in the integration suite; assert exactly one final item/grant/report per intended recipient. Send mail to the test leaver from a separate mailbox and verify the configured absence reply.
5. **HR (SC-005).** Create a connector in Settings, approve a test HTTPS receiver and copy its secret. POST an unsigned sample and inspect the mapping without creating a plan. For a verified request use the exact file bytes as below. Set BASE to the connector URL in [the contract](contracts/interfaces.md), and set SECRET from the one-time display. Map these JSON field names in Setup.

```sh
printf '%s' '{"eventId":"hr-1","type":"created","employeeEmail":"ben@example.test","successorEmail":"ana@example.test","lastWorkingDay":"2030-05-01"}' > event.json
ts=$(date +%s)
sig=$( { printf '%s.' "$ts"; cat event.json; } | openssl dgst -sha256 -hmac "$SECRET" -r | cut -d' ' -f1 )
curl -i -H 'Content-Type: application/json' -H "X-Offboarding-Timestamp: $ts" \
  -H "X-Offboarding-Signature: $sig" --data-binary @event.json "$BASE/events"
```

Use a future date and enabled test users for this scenario. Expect Live and 202, then 200 on ten identical replays and one creation in Activity. Submit a different event with an ambiguous primary email, then a reschedule and cancellation with fresh IDs and signatures. Inspect unmatched status and the From HR badge. Return 503 from the approved receiver, observe retry timing with a test clock and compare authenticated polling with callback state. Check another connector's credentials, stale timestamps, rotation, pause, deletion and an unapproved redirect. No unauthorised plan change or callback delivery should result.

6. **Operations and usability (SC-006).** Have a lead schedule unaided, a leaver explain personal selection and a successor locate a noted folder and describe transferred roles. Inspect creation/change/cancellation and every cutoff step in admin audit. Compare subscribed app events to committed transitions. Exercise the three-day and short-window reminder. With telemetry off verify no submission; with opt-in compare monthly aggregates against the fixture and inspect the export for identifying data.
