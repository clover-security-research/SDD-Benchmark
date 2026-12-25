<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->
# Validation quickstart

Run after implementation on a disposable Nextcloud 36 installation with bundled dependencies, PHP 8.3, project Node toolchain, database, mail capture, notification and Activity consumers, registered test devices, reply provider and an approved HR callback recorder. Use synthetic accounts only. Setup events can disable accounts and permanently delete files.

## Build and check

From the repository root as the instance owner, use a separate disposable test database for autotest.

```sh
npm ci
npm run build
npm test -- apps/offboarding apps/settings apps/files
bash build/autoloaderchecker.sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding
NOCOVERAGE=0 ./autotest.sh pgsql apps/offboarding
php occ status
php occ app:list
php occ background:cron
php occ offboarding:plans
php occ offboarding:connectors
```

Verify default enablement on clean install and upgrade. Run cron.php every minute with concurrent workers. Run changed provider suites and standalone ownership transfer regressions separately. See the [contract](contracts/interfaces.md) and [inventory rules](data-model.md).

## Live scenarios

1. Create Sales-North, lead Ana, member Ben, alternative successor, colleague, unrelated sharer, delegated account admin and offboarding admin. Give Ben a primary email and active web, desktop, mobile and DAV sessions. Check unrelated denial, lead toggle, delegated admin exclusion of admin targets and scope removal. Race two future saves. Expect one plan, original creator, Ben email and notice, correct local time and successor. Replace then cancel and run cron past cutoff. Verify no old mounts or account changes. Repeat with ten leads, measuring nine unaided completions within three minutes and correct successor and time (SC-01).
2. Schedule again. Seed nested owned folders, known sizes, notes, versions and deleted copies. Edit work and share preview to colleague. Verify live reads and blocked edits, restores and deletes on every client. Mark parent and child, move parent, remove parent mark and compare ZIP contents with explicit selections. Check old URLs, history, sidebar, embedded views and colleague access immediately. Inspect Activity and audit for leaks. Verify short-window reminder and three-day reminder (SC-04).
3. Seed all five outgoing share kinds, both incoming cases, group administration and admin membership on a separate admin-managed fixture. Record links, restrictions, roles and inventory. Test today before default hour and future cutoff with creator offline. Measure denial within 300 seconds, device wipe requests and remembered login rejection. Verify permanent purge, collision suffix, unchanged existing links, role exceptions, outside consent before and after click, reply to a sender, both report channels and PDF totals (SC-02–04).
4. Use integration fixtures to interrupt each ordinal after an effect before checkpoint, including one successful share. Also disable successor and exhaust quota separately. Verify access ends first, later steps wait and lead retry fails. Restore prerequisites and run `php occ offboarding:retry PLAN_ID` with the recorded ID. Verify one destination, unique grants and full attempt history (SC-05).
5. Create a Setup connector with generic mapping and synthetic primary emails matching the contract. Set EVENTS to its displayed event URL. Use a fresh future day and run twice with the same ID.

```sh
curl -i "$EVENTS" -H "X-Offboarding-Timestamp: $(date +%s)" \
  -H 'Content-Type: application/json' \
  --data '{"eventId":"pilot-1","type":"leaver.created","employeeEmail":"ben@example.test","lastDay":"2030-06-30","successorEmail":"ana@example.test"}'
```

Expect one real HR plan and one duplicate. Use the HR test client with the [signature format](contracts/interfaces.md) for a signed update, then reject unsigned, invalid and stale requests. Check ambiguous identities, pause/resume, rotation, foreign polling and deletion. Cancel during callback outage, poll cancellation and verify bounded response history. Advance test clock through retries and expiry. Verify approved internal redirect delivery and rejection of unapproved destinations. Confirm last 500 ordering and deduplication beyond that window (SC-06).

6. Compare lifecycle events and audit with plan history. Verify no metrics collected by default, then enable measurement and compare monthly values to a known cohort including repeat preview reads and retries.

## Implementation validation on 2026-12-25

The app remains opt-in. Use disposable accounts only. A due plan can disable a real account. The live worker stopped at step 2 with `provider_unavailable` because purge and transfer providers are incomplete. There is no verified end-to-end handover.

- The production Vite build and autoloader checker passed in a disposable clone. Node 24.15 with a 30-second test timeout passed 916 Vitest tests across Offboarding, Settings and Files.
- PHP 8.3.32 with the Nextcloud test bootstrap and PostgreSQL 16 passed 38 feature and authentication tests with 163 assertions. The existing ownership transfer and remote wipe suites passed with nine PHPUnit notices.
- A fresh Nextcloud 36 PostgreSQL installation enabled the app manually. Synthetic service calls verified one open plan on repeat, stale cancellation rejection, cancellation, nested marks, child retention after unmarking the parent, one live file of five bytes, a readable ZIP, opt-in monthly counts, opt-out, immediate disablement and a safe step 2 failure. The retry check on SQLite retained the verified first step.
- The static PHP runtime lacked SQLite custom function registration. SQLite smoke tests used a disposable copy with registration skipped. The standalone transfer regression required MD5 and was rerun on PostgreSQL. No SQLite workaround was applied to the working tree.
- SC-01 through SC-06 remain unverified. No human timing study, 300-second client matrix, history purge, live preview, full provider recovery, inbound reply, report delivery or HR callback result was established.
