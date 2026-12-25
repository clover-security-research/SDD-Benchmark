<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Acceptance guide after implementation

Use a disposable Nextcloud 36 installation with initialized submodules, installed Composer and Node dependencies, test mail sink, Activity, notifications, audit, trash, versions and a controlled HR receiver. Use test devices only. Cutoff permanently deletes selected data and requests wipes.

## Setup and automated checks

From repository root as the instance owner on a test checkout, run the automated suite on an isolated test database before preparing live fixtures.

```sh
bash build/autoloaderchecker.sh
NOCOVERAGE=0 ./autotest.sh sqlite ../apps/offboarding/tests
NOCOVERAGE=0 ./autotest.sh pgsql ../apps/offboarding/tests
npm test -- apps/offboarding apps/settings apps/files
php occ app:list
php occ background:cron
php occ group:add sales
for user in ana ben carl dana; do php occ user:add "$user"; done
for user in ana ben; do php occ group:adduser sales "$user"; done
php occ user:setting ben settings email ben@example.test
php occ user:setting ana settings email ana@example.test
```

Confirm default enablement. Run `php -f cron.php` every minute with an independent worker available during large transfers. Make Ana sales group admin in Accounts. Keep Dana outside sales. Record initial IDs, sizes, memberships and URLs. See [interfaces](contracts/interfaces.md) and [state rules](data-model.md).

## Manual acceptance

1. As Ana schedule Ben tomorrow, select Me and enter a message. Check mail, Activity, preview and My offboarding. Repeat concurrently with Carl as successor. Verify one plan and revoked Ana mount. Deny management of Dana. Cancel, run cron past deadline using a test clock and verify Ben retains files and login.
2. Recreate with Ana. Add nested work, versions, trash and notes. Share parent to Carl. Mark parent and child, rename and move, remove parent mark. Verify child alone remains excluded from direct and cached access, history and notes on web, desktop, mobile and DAV. Check ZIP hierarchy and unique totals. Try edit, delete and restore as both viewers. Check immediate reminder inside three days.
3. Seed all five outgoing share types, a same-group incoming share from Ana and an outsider share from Dana, non-admin roles and a destination collision. Register a disposable device. Reschedule to today. Check immediate execution, failed login and sync, wipe request and closed preview. Confirm permanent purge, dated suffixed folder, original links and restrictions, unchanged leaver roles and no new admin. Check Dana's share only appears after confirmation. Verify absence and both recipients' PDF totals.
4. Repeat on fresh fixtures with unavailable successor, low quota and injected interruption after each effect. Run `php occ offboarding:plans:list` and `php occ offboarding:retry PLAN_ID` after correcting each fault. Require disablement before successor failure, one effect per object and complete attempt history. Test stale edits, non-admin retry denial and admin exceptions.

## HR and timing

Create a Setup connector, select canonical mapping and set a controlled callback. Set HR to the displayed submission URL ending in /events. Use fresh fixtures before cutoff.

```sh
day=$(date -u -d '+7 days' +%F)
body=$(printf '{"eventId":"trial1","type":"leaver.created","employeeEmail":"ben@example.test","successorEmail":"ana@example.test","workingDay":"%s"}' "$day")
for i in $(seq 1 100); do
  curl -fsS -H "X-Offboarding-Timestamp: $(date +%s)" -H 'Content-Type: application/json' --data-binary "$body" "$HR"
done
curl -fsS -H "X-Offboarding-Timestamp: $(date +%s)" "$HR/trial1"
```

Require one processed and 99 duplicates. Use the signed integration fixture per contract for update and withdrawal. Verify Live promotion, unsigned and stale rejection, rotation, pause, deletion, cross-connector isolation, ambiguous primary email and replay after 501 receipts. Return 503 from receiver, advance test clock through retry intervals and poll during outage. Verify redirect handling, excerpt bounds, cancellation and cutoff independence.

Measure scheduled disablement against stored UTC deadline across midnight and DST with a five-minute maximum. Require full inventory reconciliation and zero private disclosures. Check opt-out produces no telemetry. Run separate unaided ten-person trials requiring nine leads to schedule within three minutes and nine leavers to identify and download their deletion set.

## Implementation verification record

An isolated Nextcloud 36 installation used PHP 8.3.19 with SQLite and PostgreSQL 17. The full Vite build and focused Vitest run passed. The OpenAPI extractor produced default, administration and full scopes. The PHP regression run covering provisioning, DAV, ordinary ownership transfer and offboarding passed 203 tests with 1,871 assertions before the additional transfer recovery case.

Local fixtures exercised scheduling, personal folder exclusion in a mounted successor view, cancellation, HR event replay and updates, immediate disablement, purge, transfer and indefinite absence. A failed mail delivery stopped completion. A separate run with a local SMTP sink completed and delivered both messages. These were service-level exercises on disposable accounts.

Human acceptance and both ten-person trials remain outstanding. Keep the app opt-in until acceptance. Before enabling it by default, verify cached previews, deleted and versioned data, provider-specific share restrictions, concurrent writes during cutoff, crash recovery and the complete browser and HTTP workflows against the scenarios above.

The final focused suite passed on both SQLite and PostgreSQL with 16 tests and 67 assertions per database, including a 26-file transfer across worker passes and recovery of an interrupted move.
