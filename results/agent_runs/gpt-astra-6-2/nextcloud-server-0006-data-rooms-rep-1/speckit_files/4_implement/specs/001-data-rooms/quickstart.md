<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Validate Data Rooms on a live instance

Run this guide after the app and its tests exist. Use a disposable Nextcloud 36 checkout for autotest, which installs its own test instance. For browser exercises use a separate development instance with the app assets built, writable private app storage, outgoing mail captured by a test mailbox, working Office/PDF conversion, team folders, Activity, admin_audit and a controlled HTTP receiver that can log requests and return selected status codes. Run occ and cron as the web service account.

## Setup and automated checks

From the repository root, with project PHP and frontend dependencies installed:

```sh
npm run build
bash build/autoloaderchecker.sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/data_rooms/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/data_rooms/tests
npm test -- apps/data_rooms
```

On the separate live instance:

```sh
php occ status
php occ app:list
php occ app:enable data_rooms
php occ app:enable activity
php occ app:enable admin_audit
php cron.php
```

Check that Data Rooms initially appears under disabled apps. Configure creator groups and sender name in Administration → Data rooms. Verify a delegated group can change settings, an ordinary user cannot, and the audit log identifies the actor. Create owner, admin, editor and viewer accounts, two bidder mailboxes and an adviser mailbox. Use separate browser profiles for each identity.

## Partner acceptance exercise

1. **Create and disclose (SC-001, SC-003).** Time creation on an owned folder, an externally shareable received folder and a team folder. Each takes under two minutes, starts in Draft and preserves file IDs. Try an overlapping root in either direction and a folder lacking share authority. Each creation fails. Give both groups Download on Accounts and only A View on a deep Contracts folder. Leave its parent ungranted. Preview each group as admin, open the room, then compare both visitors' homes, searches, direct links, exports and embeds with those previews. Inspect totals, breadcrumbs and denied responses. Only A reaches Contracts; hidden ancestor names and the other group's metadata never appear. Check Files, public shares, DAV clients and Smart Picker with each identity. Room credentials grant no native file access. Remove the owner's source-sharing authority and repeat with existing visitor sessions.
2. **Authenticate and attribute (SC-004).** Request a code for an invited and unknown email. Compare acknowledgements and captured mail. Exercise expiry, successful single use, five wrong entries, reissue during lockout and recovery after 15 minutes using a controlled test clock in automated coverage. Accept the NDA, open the same page as both visitors and compare visible email, group and timestamp. Change the NDA with both sessions open. Next page and download require fresh acceptance. Verify all pages of a downloaded short PDF and converted Office document. Test an image, unsupported file and failed conversion under both grants. Check printed output and text selection. No fallback original is offered under View.
3. **Manage the deal and bidder team (SC-005).** Verify internal viewer read/export/activity and editor reorder within their Files rights. Transfer ownership to another eligible admin and compare schedule and access. As A's lead invite the adviser, promote a replacement lead and remove the adviser during a session. The next request must fail. Try cross-group management, demotion of the last lead and concurrent invites for one remaining slot; only one invite may claim it. Inspect Participants and audit attribution. Each partner repeats the lead workflow using My team.
4. **Compare citations.** Export PDF and XLSX as each visitor and an internal member. Compare number, visible path, size and upload date for Accounts. Move, rename and reorder items, then repeat. Shared items retain matching numbers across audiences; hidden entries stay omitted. Recheck a saved link after moving a file outside the room.
5. **Record and deliver (SC-006).** Configure the test receiver and secret. Send a sample and compare its displayed status and plain text with the receiver. Use a fresh visitor session to sign in, accept, view two pages, spend a measured interval on each, download and close the room. Match the five real event types to report rows by time, actor, citation and event ID where applicable. Verify signatures against the captured body. Return 503 before accepting a retry. Confirm stable IDs and at most three retries over 30 minutes using the job runner and a controlled clock. Test both a permitted on-premises receiver and an unapproved destination. Compare filtered CSV with activity UI, Nextcloud Activity recipients and audit entries. Visitors see none of the deal-team reports.
6. **Exercise time and revocation.** Set a scheduled opening and deadline in the owner's zone. Request content immediately on either side of each boundary with cron paused. The room honors both instants. Reopen with a future deadline and try an old cookie. Sign-in is required. Test session expiry at twelve hours and group removal. Delete the room and verify saved links are retired and the original files still open in Files.
7. **Measure first page (SC-002).** Put a 300-page memorandum in the fixture. Invite 40 distinct visitors across at least two groups and accept the NDA in isolated sessions. Start document opens together and record monotonic time from each open to display of the first decoded, marked page. Include the first opening and record cache state, hardware, worker count and failures. Repeat after replacing the document with an unprepared revision. Sort each run's 40 observations; nearest-rank p95 is observation 38 and must be under two seconds. Investigate failed or missing pages before accepting any result. Compare browser observations with instance median/p95. Verify creation counts, visitors per room and webhook adoption against fixture records.

Use the [interface contracts](contracts/interfaces.md) for route and error expectations and the [data model](data-model.md) for lifecycle and concurrency invariants. Record the partner, server revision, browser, outcomes and measured timings for live review.

## Implementation validation on 2026-12-24

Local installations of Nextcloud 36.0.0 dev at server revision `f8338cb584e` exercised the working-tree app with SQLite and PostgreSQL 16. An owner created a Draft and granted a bidder group access. An invited visitor verified a code, accepted the agreement and browsed the projection. Both installations rejected code reuse and rejected the old session after closure and reopening. The shared-mount integration test also verified loss of disclosure after source-share revocation.

The renderer uses Bubblewrap and prlimit for isolation, LibreOffice for Office input, Poppler for PDF pages, ImageMagick for raster input and PHP GD for personal markings. Bubblewrap requires permission to create Linux namespaces. The validation host denied namespace creation. The PDF assembly test checked personal markings on every output page using prepared image data. Cold Office/PDF conversion, the 40-reader first-paint measurement and its two-second p95 gate remain unverified. No contributor or partner was available for the timed acceptance exercise.

The SQLite feature suite passed 27 tests with 152 assertions. A fresh PostgreSQL 16 installation passed the same cases in two runs (26 tests with 146 assertions, then the reading-interval test with six assertions). The production Vite build, both Vue tests for My Team and consent and the repository autoloader checker passed. The unit runs did not collect line coverage.

Eight Chromium scenarios passed on the SQLite web instance. They exercised the actual invitation and sign-in mail jobs, bidder-specific projections, closure, renewed consent before access, download of an unsupported document, delegation and removal. Concurrent requests verified a single winner for overlapping roots, the last invitation slot and consumption of the same code. Access checks denied anonymous reporting and restricted instance metrics to administrators. A projection requested during reorder contained one complete revision with consistent citations. These runs used separate browser contexts for visitor identities.
