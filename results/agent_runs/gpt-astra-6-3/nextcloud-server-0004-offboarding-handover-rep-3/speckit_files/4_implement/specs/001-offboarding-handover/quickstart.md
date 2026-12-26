<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Validation after implementation

Use a disposable Nextcloud 36 installation with test mail capture, inbound responder, notification and Activity support, versions, trash, sharing providers, registered clients and a controlled callback receiver. Run as the server account. Never use production accounts for purge tests.

```sh
composer install --no-dev --working-dir=apps/offboarding
npm run build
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


## Implementation validation on 2026-12-25

The disposable Nextcloud 36 instance used PHP 8.4, local storage, SQLite and a local SMTP capture service. Install the app's locked Composer dependencies before exercising reports. The server autoloader and the app's PDF dependencies have separate Composer roots.

Callbacks default to no approved destinations. Configure the exact URLs in the system array `offboarding_callback_urls` and the permitted IPv4 addresses in `offboarding_callback_ips`, keyed by hostname. Include each permitted redirect target. Metrics default to off. Set the system boolean `offboarding_metrics` to true only for the opt-in exercise. Use an isolated Setup connector because unsigned events can operate on real accounts before promotion.

The automated DAV scenario used authenticated accounts and confirmed new work appeared, writes and deletes were denied, a personal folder disappeared from the successor view, and cancellation removed access. The live cutoff exercise disabled a disposable account, removed a nonempty personal folder, moved the work file with its contents intact, created a dated destination, and completed through step eight with private PDF generation and captured report mail. The worker was driven directly. A failed purge was retried after correcting the versions provider integration. The automated provider test also seeds a stored file revision.

The callback outage test used an HTTP fixture returning 503. The database tests use controlled job times. The PostgreSQL harness was adapted outside the repository to select the available PHP binary and prepare its disposable database. The autoloader checker used a temporary index containing the generated class maps to check repeatability without staging changes in the contributor's index.

Two pairs of concurrent local handovers used eight 8 MiB work files per account plus a small text file. All four outputs matched their input bytes. The four ZIPs passed CRC checks and contained the expected personal files, including a 4 MiB file. Isolated archive generation peaked at 26 MiB of allocated PHP memory. This is a single sample, not a worst-case bound.

The first pair exposed SQLite contention during an immediate update. Reserving the writer before reading the plan prevented that failure in the second pair. Both accounts in the second pair were disabled within 0.3 seconds of starting the update. A database error interrupted one step-one worker after disablement. An authorised `occ offboarding:retry` resumed it and the plan completed. This verifies recovery on local storage. It does not establish scheduled latency, client-side logout, or uninterrupted execution under load.

The cutoff integration test covers a stored version, nonempty private folder, existing destination, direct and public shares, group roles, administrator exclusion, indefinite absence, PDF and report recipients. The recovery tests exercise expired claims at all eight steps, replay after a confirmed effect and stale jobs. The mail and federation providers still require end-to-end exercises.

### Automated checks

The final SQLite run passed 186 tests with 1,405 assertions across Offboarding, Files ownership transfer, sharing and DAV. The PostgreSQL Offboarding run passed 41 tests with 373 assertions before the additional ancestor-rename case. Vitest passed 76 tests in 17 suites. The production build, autoloader repeatability check, and all six steps of the live DAV scenario passed. The generated distribution was removed after build validation. Rebuild assets before browser testing.

### Outstanding validation

- No maintainer decision or participant results are recorded. The contributor-led review and unaided exercises still require people. No external message was sent.
- Repeat concurrent handovers at production scale and measure ZIP memory use and the five-minute cutoff target with a dedicated minute cron. Test physical client wipe requests and inbound mail replies with registered clients and a responder.
- Check public and embedded reads, archived identities across path reuse, and each sharing backend on a representative instance. The live DAV scenario covers ordinary owned work. Historical downloads are exposed separately through the web routes. Array and provider operations can still span a large directory or a complete transfer.
- Before submission, split review into scheduling and access policy, Files and DAV integration, execution and provider changes, and HR and operations. Review the inherited roles, Setup behaviour, deletion semantics and callback allowlists with maintainers.
