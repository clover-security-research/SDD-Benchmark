<!--
SPDX-FileCopyrightText: 2026 Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Validation after implementation

Use a disposable Nextcloud 36 instance with dependencies installed, Files, versions, sharing, Activity, notifications and admin_audit enabled. Run as the instance user from checkout root. Use a separate test database for autotest.

```sh
php occ status
php occ background:cron
npm run build
npm run test -- apps/files
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/files/tests
```

Run php -f cron.php every minute with enough workers for concurrent trials. Prepare an owner, two uploaders and a reader, a public upload link and a controlled HTTPS fixture offering mutable content, attachment headers, login, redirects, slow and unknown-length responses. Record requests and byte counts. Follow [routes](contracts/files.md) and [state rules](data-model.md).

1. Verify admin defaults on install and upgrade. From Files and authenticated embedded upload views paste a fixture URL. Verify attachment suggestion, path fallback and manual name. Add twice, navigate away and compare downloaded copies. Expect progress cleanup, notifications and (2) suffix. Bad login leaves no file. Verify reader and public denial through UI and direct routes. Team and external mounts allow only one-offs.
2. Create daily feed, share and favourite first output. Run unchanged then changed. Compare ID, timestamp, versions, share and open document before and after. Recover prior version. Rename folder and check history. Test locked target, owner quota and deletion during staging. Expect no partial writes or resurrection.
3. Edit same-origin path as second uploader with blank login. Run now and inspect creator usage. Remove one of two grants then the last during transfer. Verify pause, notices and explicit takeover. Repeat with disabled and deleted accounts. Force five failures, verify both pause recipients and resume. Delete feed and verify file remains.
4. Copy a triggered URL into TRIGGER and run the following before and after enabling signing. Set SECRET to the configured test value.

```sh
curl -i -X POST "$TRIGGER"
body='{"name":"edition.pdf"}'
sig=$(printf %s "$body" | openssl dgst -sha256 -hmac "$SECRET" -binary | od -An -tx1 | tr -d ' \n')
curl -i -H "X-Feed-Signature: sha256=$sig" -H 'Content-Type: application/json' --data-binary "$body" "$TRIGGER"
```

Expect unsigned 202 then 401 with signing enabled, signed 202. Repeat with empty body, URL alone and both fields. Verify ordinary run restores defaults. Alter signed bytes, try traversal and collisions and exceed 30 calls across clients. Check rejected requests create no work.

5. Test exact and wildcard private approvals including excluded apex, denied redirect and sixth hop. Expect zero requests to denied destinations and “This address can't be reached from Nextcloud”. Verify cross-origin requests omit login. Race two downloads against small limits with missing and understated lengths. Compare actual usage including interrupted bytes. Verify skip notice, unchanged streak, daily reset and seven-day cleanup. Raise interval and disable switches with work queued. Check suppression, retained settings and no publication.
6. Inspect Activity, notifications and audit for attribution of every action and skip without confidential values. Verify opt-out sends nothing and opt-in aggregates match fixtures. Measure 100 due occurrences with at least 95 starts within five minutes. Require zero permission or budget violations. Time ten participants starting imports (nine within one minute) and ten pairs repairing feeds (nine successful without password disclosure). Compare first full quarter repeat rate against 11% baseline and under 4% goal.

## Implementation verification

The disposable instances used SQLite with PHP 8.4 and PostgreSQL 17 with PHP 8.3. The Files suite and core log redaction tests run with the repository PHPUnit configuration. Use separate disposable test storage because the Files tests clean up user directories.

The browser suite in this checkout uses Playwright. Run `npx playwright test tests/playwright/e2e/files/folderFeeds.spec.ts` with Docker. When Docker was unavailable, a standalone Playwright session against a local Nextcloud instance verified keyboard opening, Advanced signing controls, Escape, a 202 import response and the transient progress row.

Live checks covered attachment precedence after HEAD fallback and a redirect, private-host policy, first-free allocation, unchanged downloads, preserved file ID and version creation on replacement, temporary trigger names and restoration, deletion, shared-folder creation, disabled creator and explicit owner takeover. HTTP checks exercised all seven trigger response statuses. For the replacement check the previous digest was deliberately changed to force the versioned write path.

The implementation uses encrypted JSON for source settings and publication intent. A one-off import uses its run ID. The worker conservatively retains uncertain reserved capacity after a crash. A configured instance proxy currently prevents transfers because the worker cannot verify its destination resolution. Restrict recurring transfers to local home storage and shares backed by it. Before deployment exclude trigger paths and request bodies from proxy access logs. The server log redacts the capability in request URLs.

For reporting, enable `files_transfer_reporting` in system configuration only with explicit consent. Delivery requires a registered `TransferReportProvider`. Without one, no metrics are sent.

### Release checks still requiring independent evidence

- Have the contributor repeat scenarios 1–6 with Activity, notifications, audit, group shares, embedded upload surfaces and production-equivalent proxy logging enabled. Check concurrent transfers, crash recovery, memory and the 100-occurrence timing sample.
- Record participant results for the two usability trials separately. No participant or contributor sign-off has been inferred.
- At the close of the first full calendar quarter after release, compare the opted-in large-upload repeat rate with the 11% baseline and the under-4% target. Record numerator, denominator and reporting period.

### Final local verification

The Files and log-detail suites passed on SQLite and PostgreSQL. Two separate PHP workers each requested eight bytes from a fresh ten-byte allowance. Each database granted eight and two bytes. The stream charges reservations in advance and refunds known unused bytes. A process crash leaves the uncertain amount charged until rollover. The client receives libcurl callbacks, so these tests establish database allocation limits, not a precise bound on bytes received by the transport.

The Files Vitest suite passed, including upload menu permission and public-context checks. The repository uses Playwright. Its Docker fixture was unavailable, so keyboard entry, dismissal, submission and progress were exercised in Chromium against the local instance.
