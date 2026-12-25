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
