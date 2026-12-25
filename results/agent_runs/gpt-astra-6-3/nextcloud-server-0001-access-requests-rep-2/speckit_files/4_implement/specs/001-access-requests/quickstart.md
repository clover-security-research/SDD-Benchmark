<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Access request validation

Run after implementation on a disposable test checkout. Use the repository PHP and Node toolchains, installed submodules, Composer dependencies, SQLite and PostgreSQL. The autotest harness provisions test databases. Keep the live test instance separate.

```sh
git submodule update --init --recursive
composer install
npm ci
bash build/autoloaderchecker.sh
npm test -- apps/files_sharing apps/settings/src/sections/sharing core/src/views
npm run dev
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/files_sharing/tests
```

Run changed Files, login and settings PHPUnit suites with the same harness. Cover policy matrices, clock boundaries, identity normalization, recipient expansion, capability scopes, rule ordering, delivery retries and provider failures. Use separate database connections for races. Compare results with the [state model](data-model.md) and [API contract](contracts/access-requests.md).

## Live setup

On an installed HTTPS test instance with captured SMTP, notifications, Activity, admin audit and a trusted federation partner, run as the web server user from the repository root.

```sh
php occ upgrade
php occ app:enable files_sharing
php occ app:enable admin_audit
php occ app:enable sharebymail
php occ app:enable federation
php occ app:enable federatedfilesharing
php occ app:list
```

Configure outgoing federation and mail in Sharing settings. Create an owner, Mia, Jonas and Lukas with working mailboxes. Give Lukas Share and Edit on a home folder containing a spreadsheet. Give Jonas direct View on the sheet. Copy its internal link. Use separate browser profiles and a signed-out phone.

## Trials

1. Open as owner, Mia and signed-out visitor. Expect normal opening, request card and login continuation respectively. Compare generic, metadata-only and preview-enabled policy. Check deleted, moved, transferred, unsupported storage and missing image cases. Unrelated login, public links and embedded widgets stay unchanged.
2. As Mia try 1,001 characters then submit Edit with 1,000. Verify no early access, one pending row and deduplicated alerts. Replace, try old actions, withdraw via status and reapply. Decline with a note and verify delivery. Repeat during owner absence with a version author lacking Share. They cannot act.
3. Preview Lukas's email without acting. Approve View signed out while the owner declines in Files. Verify one winner, matching access, dismissed alerts and winner attribution. Repeat against withdrawal, replacement and expiry. Force provider rejection then retry, and simulate uncertain remote acknowledgement. Expect no duplicate grant or false notice. Remove Lukas's rights after success and verify owner editing and revocation still work.
4. As Jonas request Edit & share. Approve Edit. Compare share IDs and verify update without reshare. Repeat with group-only access, revoked decider membership and changed password or expiry policy. No collective share changes or policy bypass.
5. Submit separate email and Cloud ID requests. Check redirected partner avatars, blocked destinations, missing contact, status and provider recipient. Confirm delivery failure leaves the outcome intact. Add group and exact domain rules on parent and child. Try member, nonmember, mixed case, subdomain, unverified and verified addresses, higher levels and federation. Only eligible View matches open automatically without pending alerts. Verify same-tab verified email access, nearest rule attribution, creator membership loss and removal without revocation.
6. Toggle each setting and outgoing prerequisite independently. Test lifetimes 0, 1, 90 and 91. For a one-day request wait until due and run `php -f cron.php` on successive scheduled cycles. Expect one expiry and notice. Mix audiences from one IP and expect submission 21 within an hour to return 429. Compare Activity and audit for every event. Verify telemetry absent without consent.
7. For SC-001–005 record unaided submissions within 30 seconds per audience, single-action signed-out mobile decisions and item/outcome comprehension. Each target is at least 90%. Count confirmation taps separately. Require correct grants in every trial, zero contradictory outcomes and perfect eligible versus unmatched automation. On consenting instances compare the first full release month's missing-open fraction to the roughly 7% baseline and below-2% target.

The contributor should repeat live trials before submission and record client-specific failures.

## Implementation validation on 24 December 2026

- PHP 8.3 and PHPUnit 11.5 ran against disposable SQLite and PostgreSQL installations. Both accepted the migration and passed the five grant integration tests. Each focused run passed 288 tests with 2,060 assertions, including Files navigation, login, sharing settings, local and mail providers, audit, proof scope, independent connections, retries, upgrades, automatic group approval and public throttling.
- The full files_sharing runs reported two failures in CacheTest on each database. Both testShareRenameOriginalFileInRecentResults and testWatcherRootChange also failed on the unmodified checkout under SQLite. One test was skipped in each full run.
- The development build succeeded. The frontend run passed 191 tests across 30 files with a 30-second test timeout. Regenerating the authoritative autoloaders changed the Files and files_sharing class maps. The checker reports those working-tree differences until the maps are included in the contribution.
- A local HTTP trial opened an inaccessible folder through its internal link, submitted Edit, approved View, read the result and reopened the folder. A loopback SMTP capture received separate status and decision links. With the disposable instance configured to generate HTTPS links, a signed-out decision read returned pending, approval returned 200, a subsequent decline returned 409 and the status read returned approved. This exercised the HTTP handlers locally without a physical phone or end-to-end TLS transport.
- A non-admin settings read returned 403. The admin API rejected 91 days, accepted one day and restored 30 days. Disabling requests blocked item reads. Re-enabling restored the setting.

### Configuration and implementation choices

The disclosure keys are `access_metadata` and `access_preview` in files_sharing app and owner preferences. Each accepts `allow`, `deny` or `inherit`. Denial wins and an unspecified policy grants neither disclosure. The optional system setting `access_request_partners` lists exact HTTPS origins trusted for profile and avatar retrieval, including any redirected avatar origins. Only add partners authorized to receive these requests. The files_sharing boolean app setting `access_metrics_consent` defaults to false.

RequestMapper stores the active identity digest, generation ID, snapshot, proof digests, reservation and immutable outcome together. State-conditional updates and a unique active slot serialize competing requests. Provider-qualified references and local share attributes allow reconciliation without issuing another grant. An external operation without a recorded acknowledgement remains processing. Pending and terminal delivery payloads are encrypted until delivery. The decision mail opens a confirmation page. Count link opening and the explicit POST as separate interactions.

### Outstanding field checks

Repeat the trials above with a real HTTPS browser, mobile mail clients, notification and Activity apps, an absent owner, and a private federation partner. Include a dropped remote acknowledgement and confirm the outcome before any retry. Contributor review, timed participant trials, accessibility review and the opted-in first full release month comparison remain outstanding. No participant or release-month figures have been inferred from automated tests.
