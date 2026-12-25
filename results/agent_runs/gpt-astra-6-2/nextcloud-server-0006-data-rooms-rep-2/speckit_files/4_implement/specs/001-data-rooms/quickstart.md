<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Validate Data Rooms on Nextcloud 36

Run this guide after implementation. Use a disposable server checkout and database for autotest and a separate live test instance for the manual review. Start from the repository root with PHP 8.3+, project dependencies and submodules installed, Node 24, Docker for Playwright, a working test mailbox, cron, Activity and admin_audit. Configure the private renderer with Office-to-PDF and multipage PDF/image decoding. Prepare an approved HTTP test receiver that records bodies, signatures and timestamps and can return a temporary error.

## Build, enable and run

```sh
npm ci
npm run build
bash build/autoloaderchecker.sh
NOCOVERAGE=0 ./autotest.sh sqlite ../apps/data_rooms/tests
NOCOVERAGE=0 ./autotest.sh pgsql ../apps/data_rooms/tests
npm test -- apps/data_rooms
npm run playwright:install
npx playwright test tests/playwright/e2e/data-rooms
```

On the live instance run the following as the Nextcloud service account. Confirm that the first listing shows Data Rooms disabled on a fresh installation.

```sh
php occ app:list
php occ app:enable data_rooms
php occ app:enable activity
php occ app:enable admin_audit
php occ background:cron
```

Create seller accounts Marc and Sophie, a team viewer and editor, and separate mailboxes for two bidder leads and an adviser. Prepare one owned folder, one externally reshareable received folder and one team folder with equivalent authority. In each put a shared document and private bidder folders. Include a granted leaf beneath a hidden parent, a PDF, Office file, image, unsupported type and an independent Files link. Keep copies of source checksums, file IDs and the ordinary link for the deletion check. Use separate browser profiles for visitors.

## Acceptance runs

| Scenario | Procedure and expected result |
|---|---|
| Creation and handover (SC-001) | Time Files action to Draft for each folder kind, using prepared name, NDA and deadline. Each completes in under two minutes with original node IDs. Try an account lacking external share authority and two simultaneous creates on nested/aliased roots. Expect denial and at most one reservation. Add Sophie as admin with independent source access, transfer, remove Marc and verify groups and grants survive. |
| Lifecycle and admission | Schedule opening, close while Draft, run `php cron.php` after scheduled time and verify Closed. Reopen with a future deadline. Known and unknown email requests display the same message, only one mailbox receives a code. Test expiry, duplicate use, five wrong submissions and 15-minute pause with the automated clock fixture. Recheck a live session after 12-hour expiry in the time-controlled suite. Verify that closure at deadline applies with cron paused and reopening requires sign-in. |
| Bidder isolation (SC-003) | Prepare Northwind and Ostara with a common grant, disjoint private grants and a nested override. Compare admin Draft preview to admitted bidder home, search, index PDF/XLSX, page and download. Hidden folders leave no names or counts in rows, paths, suggestions or network payloads. Shared citations match. Direct entry IDs without a grant return 404. Change NDA, remove a grant, then remove a group while a viewer is open and verify the next action enforces each change. |
| Reader and evidence (SC-004) | Accept NDA in each profile and alternate visits to the same pages. Inspect every page of a multipage PDF and Office download using small fixtures. Marked pages show requesting email, group and time. View permits only marked images for supported types. Confirm print suppression, image original with Download and card for unsupported type. Replace the source mid-view and force a conversion failure. Verify revision refresh and error with no original fallback. Reorder and move a file, then compare both exports again. |
| Bidder staffing (SC-005) | Lead invites adviser, promotes another participant and removes adviser in one session. Verify inviter in admin view, uniform admission flow, immediate loss of access and scoped team list. Try member management, last-lead removal and two invites for the last place. Expect denials and exactly one new place consumed. |
| Integrations and reporting (SC-006) | Open two pages for measured intervals, download and close. Team viewer filters by visitor/group, reads the Nextcloud feed and exports CSV with durations. Confirm all five event types reach receiver and signatures match its copy of the exact request bytes. Simulate a temporary 503 and observe the same event ID on retry within 30 minutes. Verify test status/body, denied unapproved destinations, read-only team viewer permissions and successful delegated settings edits. Inspect audit entries for settings, lifecycle, grants, invitations/removals, groups and receiver changes. Compare local aggregates to fixture counts. Each of four partner sellers identifies the bidder for a selected document and verifies CRM receipt. |
| Other Files contexts and cleanup | Check authenticated Files, ordinary public link, Smart Picker and reference widget. Room-only controls appear only with the required authenticated folder context. Direct ordinary Files/DAV/preview routes never accept a room session as file authority. Delete the room. Its URL, bindings, grants and sessions cease working while source IDs, checksums and the independent link survive. |

## First-page performance (SC-002)

Prepare the 300-page memo and 40 admitted profiles with read rights. In the Playwright fixture start document selection concurrently, record elapsed browser time through decoding and painting the first **personalized** image, then verify its identity. Include the first opening, with browser caches empty. Run with normal Draft prewarming and repeat immediately after a file replacement to exercise cold derivatives. Record readiness, failures, cache state, worker concurrency, storage, hardware and input size. Sort the 40 measurements and report the 38th as nearest-rank p95, alongside the median and failure count. Require all opens to succeed and p95 below two seconds. Review cold and warm results separately and retain failed opens in the run report. Repeat the live scenarios as the human contributor before submission.

See the [interface contract](contracts/rooms.md) for HTTP and representation details and the [data model](data-model.md) for lifecycle and consistency rules.

## Implementation verification, 2026-12-25

On a local Nextcloud instance, two Chromium profiles independently requested email codes, signed in and accepted the NDA. Buyer A saw only its folder and Offer.txt. Buyer B saw only its folder and Other.txt. Closing the room succeeded. PHP integration tests also compared personalized JPEG output from the same cached neutral pages and exercised PDF and XLSX index export.

A cold open of the 300-page PDF reached the renderer. The host kernel denied Bubblewrap permission to create its isolation namespace before the first page could be decoded. SC-002 has no measured median or p95 on this host. Live Office conversion, receiver delivery and four-partner acceptance remain unverified.

The browser load test reads the JSON file identified by `DATA_ROOMS_LOAD_FIXTURE`. Supply a `cold` object and a `prewarmed` object, each with the room ID in `room`, the document button label in `document` and 40 Playwright storage-state paths in `storageStates`. Use a distinct admitted profile for each path. The two-bidder browser test reads captured mail from the Mailpit server identified by `DATA_ROOMS_MAILPIT_URL`.

The production build, autoloader check and eight Vitest tests passed. PostgreSQL ran 25 PHPUnit tests with 93 assertions. SQLite ran 24 with 90 assertions and skipped the PostgreSQL-specific two-process reservation case. The repository Playwright runner reached the disposable server's cron initialization and exceeded its five-minute startup timeout before executing any tests. The two-profile browser result above was collected independently against the native instance.
