<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Data Rooms validation after implementation

Use a disposable installed Nextcloud checkout with PHP and frontend dependencies installed, HTTPS, a test mail sink, Activity, admin_audit, working scheduled jobs, the [rendering prerequisites](research.md) and an approved recording CRM. Run from repository root as the appropriate development or web-server account. The app and its tests are planned outputs.

```sh
npm ci
npm run dev
bash build/autoloaderchecker.sh
npm test -- apps/data_rooms
NOCOVERAGE=0 ./autotest.sh sqlite apps/data_rooms/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/data_rooms/tests
```

Use isolated test databases. On a separate live fixture check the app initially appears disabled, then run

```sh
php occ app:list
php occ app:enable activity
php occ app:enable admin_audit
php occ app:enable data_rooms
php occ background:cron
php -f cron.php
```

Keep cron running every minute through delivery trials. Use separate browser profiles and test addresses. Compare results with [interfaces](contracts/interfaces.md) and [state rules](data-model.md).

1. Configure creator eligibility as a settings delegate and confirm no team access. Prepare owned, shared and team folders with a shared contract, restricted financials and private bid folders. Time ten eligible users from Files action to saved named draft with NDA and deadline across all types. Require nine under two minutes and unchanged file IDs. Reject duplicate mount aliases, nested creation and nesting moves via Files and DAV. Confirm ordinary links still work.
2. Add admin, editor and viewer accounts. Check each role against the route table. Transfer ownership and remove the former owner. Confirm remaining administration and unchanged deadline. Schedule opening and compare draft previews against a written 50-group grant matrix including overrides and directly visible children. Repeat as visitors for search, counts, embedded links, pages, downloads and both index files. Require zero disclosures. Reorder 4.2.7 and move a file outside. Verify consistent new numbers, gaps and immediate loss of access.
3. Compare invited and unrelated code prompts and mail. With a controlled test clock check replacement, reuse, ten-minute expiry, five failures, resend during pause, recovery at 15 minutes and absolute 12-hour expiry. Decline then accept, revise NDA during reading and confirm renewed consent before direct page and export access.
4. Set cap three before group creation. Race two invitations for the final seat and expect one success. Verify inviter attribution, last-lead protection, cross-group denial and immediate revocation after removal. Have ten new leads invite and promote unaided. Require nine successful easy or very easy ratings.
5. Open a 300-page memorandum simultaneously in 40 verified sessions on partner networks. Include first open, record all timings including failures, sort and require sample 38 below two seconds. Repeat after revision and inspect every page for correct attribution across readers, including Office PDFs and images. Check original-format permitted downloads, View denial, print suppression and unavailable state with conversion offline.
6. Send a sample to an approved internal CRM and verify safe feedback without history. Check an unapproved target and redirect are refused. Record all five real event types, interrupt delivery then recover before the final retry. Compare IDs, timestamps and signatures and require receipt within 30 minutes. Disable while queued and confirm no further sends.
7. Reconcile visits, visible page intervals, consents and downloads with Activity and CSV after removal and reorder. Check audit attribution and secret exclusion. Verify counts, percentiles and webhook adoption against the fixture. Cross the deadline during reading, repeat close and check one closure. Simulate missed opening past deadline. Reopen with a fresh deadline and require sign-in. Delete and verify dead link, intact source and unrelated shares.

## Validation record for 2026-12-24

The development build, autoloader check, PHP syntax checks and frontend lint passed. Vitest passed seven tests. The isolated SQLite and PostgreSQL runs each passed 17 tests with 522 assertions. A local Nextcloud HTTP request loaded the join page with no-store and no-referrer protections. These results cover automated checks only.

| Criterion | Evidence and remaining trial |
| --- | --- |
| SC-001 | Draft creation exercised with test accounts. No timed creator trial. |
| SC-002 | Percentile calculations tested with synthetic samples. No 40-reader cold run on a 300-page file. |
| SC-003 | Automated 50-group visibility, search and index checks passed. Full browser and export comparison across all audiences remains open. |
| SC-004 | Tests checked attribution inputs with a substitute renderer, access denial, revocation and closure. Actual Office, PDF and image output needs inspection. |
| SC-005 | Role controls, inviter visibility and capacity feedback passed component checks. No first-time lead ratings collected. |
| SC-006 | Tests exercised five event types, signature stability, retry timing, recovery and cancellation with a simulated destination. Receipt at a live CRM remains unverified. |

### Implementation and coverage notes

The app shares controller dispatch, record persistence and Vue views across roles. The migration uses indexed records with some child data including grants and challenges embedded in encrypted parent records. This differs from the individual typed mappers and tables specified in T006. Before submission, verify the full request-token matrix, independent shares and DAV moves, competing requests and cron jobs, Activity and audit recipients, and parsed exports across all three audiences. Run steps 1–7 above with human testers and record measured outcomes.
