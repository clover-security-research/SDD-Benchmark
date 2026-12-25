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
