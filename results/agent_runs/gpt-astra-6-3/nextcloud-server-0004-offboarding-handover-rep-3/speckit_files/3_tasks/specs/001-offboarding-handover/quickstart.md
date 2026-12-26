<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Validation after implementation

Use a disposable Nextcloud 36 installation with test mail capture, inbound responder, notification and Activity support, versions, trash, sharing providers, registered clients and a controlled callback receiver. Run as the server account. Never use production accounts for purge tests.

```sh
php occ status
php occ app:list
php occ background:cron
php occ group:add sales-north
for uid in ana ben chris outsider; do php occ user:add "$uid"; done
for uid in ana ben chris; do php occ group:adduser sales-north "$uid"; done
php occ offboarding:plans
php occ offboarding:connectors
```

Assign primary addresses matching [the example](contracts/interfaces.md), make Ana a Sales-North group admin and configure system cron to run php cron.php every minute. Use a separate disposable test checkout for automated tests with installed development dependencies.

```sh
bash build/autoloaderchecker.sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding
NOCOVERAGE=0 ./autotest.sh pgsql apps/offboarding
npm test -- apps/offboarding apps/settings/src/sections/account-management
```

1. In Accounts schedule Ben with Ana for tomorrow. Check both messages, Activity and immediate mount. Race a second save, verify one ID, replace Ana with Chris and cancel. Verify revoked access and unchanged files after deadline. Deny outsider management, toggle lead creation and compare delegated user, Offboarding and instance admin rights.
2. Repeat with nested folders, notes, renamed folders, versions, deleted data and pre-existing links. Share work onward then mark overlapping ancestors. Compare leaver ZIP entries and totals to source. Verify zero marked names or bytes in web, search, DAV, desktop, mobile, embedded views, public links and history. Deny writes and restore. Unmark and verify remaining exclusions. Check reminder on both sides of three days.
3. Seed all outgoing share types, incoming shares from Chris and outsider, group roles and a destination collision. Record checksums, link restrictions and memberships. Test today before 18:00 and a future saved deadline offline. Time access loss on existing sessions and devices within five minutes. Check wipe requests precede purge, no recoverable personal copies, identical work checksums, working restricted links, one copy of eligible roles and outsider consent only on click. Send mail to verify indefinite reply. Compare both PDFs with audit and Activity.
4. With test fixtures interrupt each of eight steps after a partial effect. Include an ineligible successor before purge. Confirm disablement and safe stop, restore eligibility or correct cause, then run `php occ offboarding:retry PLAN_ID`. Verify one reconciled result, retry history and no repeated completed effects per [model](data-model.md).
5. Create a controlled Setup connector. Save the contract example as event.json and set URL to its displayed event address.

```sh
curl -i -H 'Content-Type: application/json' -H "X-Offboarding-Timestamp: $(date +%s)" --data-binary @event.json "$URL"
```

Use fresh accounts and a future day. Repeat for duplicate, then use the pilot sender with contract signing for a new update ID. Check Live rejects unsigned polling and submissions. Exercise unmatched addresses, cancellation replay, pause, resume, rotation and deletion. Simulate callback failure and approved redirects, verify polling distinguishes absent attempts and errors, retry schedule and 500-row retention. Compare opt-in monthly totals with fixtures and verify no collection when off.

6. Run unaided pilot exercises. Require nine of ten leads to schedule within three minutes and at least 90% of successors to find work and note and rate readiness at least 4/5.
