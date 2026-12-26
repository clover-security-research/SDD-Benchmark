<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->

# Data Rooms validation after implementation

Use a disposable Nextcloud 36 checkout with submodules, PHP 8.3+, repository Node toolchain, SQLite and PostgreSQL test prerequisites. Keep autotest separate from the live fixture because it resets test data. From repository root run the planned suites.

```sh
npm ci
npm run build
npm test -- apps/data_rooms
bash build/autoloaderchecker.sh
NOCOVERAGE=0 ./autotest.sh sqlite ../apps/data_rooms/tests
NOCOVERAGE=0 ./autotest.sh pgsql ../apps/data_rooms/tests
npm run playwright:install
npm run playwright:setup
npm run playwright -- data_rooms
```

Follow tests/playwright/README.md for browser environment setup. On a separate HTTPS test instance configure captured SMTP, minute cron, an approved HTTP recorder with switchable 503/200 responses, team folders, Office conversion, restricted multipage PDF rendering, XMLWriter and ZIP. Run as the web server account.

```sh
php occ app:list
php occ app:enable admin_audit
php occ app:enable activity
php occ app:enable data_rooms
php occ background:cron
php -f cron.php
```

Confirm Data Rooms initially disabled. Install Activity and team folders in the test instance if absent. Use separate browser profiles and compare responses against [HTTP contracts](contracts/http.md) and [state rules](data-model.md).

1. Delegate Data rooms settings and restrict creators. Confirm defaults, audit change and deny delegate room reads. Time ten eligible organisers with prepared NDA across owned, shared and team folders. At least nine create drafts in under two minutes. Race creation on root, alias and descendant. Expect one room and unchanged source.
2. Add Sophie as admin, transfer ownership and remove Marc from team and source share. Verify draft preview emits no visits. Schedule opening and deadline across owner zones. Confirm access at opening, denial on next request at closure, fresh verification on reopen and dead link after closed deletion with ordinary shares intact.
3. Prepare 50 groups with a common Download folder, private folders, nested View overrides and granted children below hidden parents. Compare each preview and admitted browser against a fixture manifest across tree, search, direct reads, actions, PDF and XLSX. Require zero extra names, paths, participants or downloads. Reorder as editor, deny viewer reorder, verify common numbers and gaps. Move out and replace files and verify fresh results.
4. Compare invited and unknown email responses and captured mail. Exercise code replay, ten-minute expiry, five failures across resend, 15-minute pause and 12-hour expiry with controlled test clock. Check NDA before listing, change version mid-session and retry direct page and export. Repeat after participant and group removal. Every next protected call must fail.
5. Give ten new leads one free seat each. At least nine independently invite, promote and remove. Verify inviter and seat reuse. Race two invites for one seat. Reject last-lead loss, cross-group actions and demoted lead changes.
6. Start 40 isolated visitor contexts on the same 300-page PDF with empty rendition cache. Record selection to decoded, painted marked page including first opener. Require all 40 samples and sorted sample 38 below 2000 ms. Check each displayed image and every PDF/Office download page against recipient, group and time. Test image originals, unsupported cards, print suppression and converter failure with retry only.
7. Script sign-in, acceptance, two pages with a hidden interval, download and closure. Reconcile all views, durations and attribution in Activity and CSV after reorder and removal. Deny visitors and former team members. Check admin metrics against fixtures. Inspect audit events for settings, lifecycle, group, grant, roster and URL changes.
8. Test synthetic signed delivery and response display. Compare five real event types and signatures at recorder. Return 503, restore before minute 30 and verify stable event ID, bounded retries and uninterrupted local reads. Confirm denied destinations remain denied for tests and jobs.
