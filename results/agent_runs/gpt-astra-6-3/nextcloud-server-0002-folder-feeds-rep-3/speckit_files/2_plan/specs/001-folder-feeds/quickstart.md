<!-- SPDX-FileCopyrightText: 2026 Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->
# Validation guide

Run after implementation on disposable Nextcloud 36 installations, one fresh and one upgraded. Use a configured database, installed PHP and frontend dependencies, working cron, two workers, notifications, Activity, audit, versions, trash and an Office integration. Use test accounts for owner, two uploaders and a reader. Provide a controlled HTTP(S) fixture serving report.pdf with configurable headers, delays, redirects and body revisions. Keep test secrets out of logs.

## Setup and automated checks

From the checkout root, run the isolated test suite separately from the live installation.

```sh
bash build/autoloaderchecker.sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/files/tests
npm test -- apps/files/src
npm run build
```

On the disposable live instance run as the web server user.

```sh
php occ upgrade
php occ status
php occ background:cron
php cron.php
```

Schedule that last command every minute. Check [policy defaults and HTTP responses](contracts/files.md) on both installations. Create a shared project folder, a second independent grant, a read-only share and a public upload link. Use browser network tools to compare UI and direct API results.

## Acceptance runs

1. Paste the fixture URL, check response filename and URL fallback, invalid names and an explicit override. Submit twice concurrently and leave Files. Expect two distinct complete files, numbered suffix (2), success notices and no lingering placeholder. Verify custom Upload, read-only, public and embedded contexts. On Team and external mounts verify import works and recurrence is refused.
2. Create each schedule. Run cron and verify immediate first delivery, direct folder tab and next time. Share, favourite and open the result. Alternate changed and identical fixture bodies for 100 refreshes. Compare bytes, ID, share, favourite, Office reference, timestamps and version counts after each run. Expect versions only for changes. Move the folder, rename via edit, queue overlapping runs and delete the target during a delayed run. A same-name replacement must survive untouched. Deleting only the feed keeps its file.
3. Have the second uploader repair a protected path without receiving credentials. Verify cross-origin edits require explicit auth choice. Remove one grant then the last during a delayed download. Verify only the latter pauses, prevents publication and informs members. Restore access and confirm explicit resume transfers responsibility. Repeat for disablement and deletion with surviving storage. Check five failures, intervening budget skips, unchanged reset and owner notice against [state rules](data-model.md).
4. Set TRIGGER to a disposable copied URL. Run the first two commands unsigned. Enable signing and set SIGNING_KEY to the fixture secret. Repeat the empty unsigned call expecting 401, then run the signed call.

```sh
curl -i -X POST "$TRIGGER"
curl -i -H 'Content-Type: application/json' --data-binary '{"filename":"build.pdf"}' "$TRIGGER"
signature=$(printf '' | openssl dgst -sha256 -hmac "$SIGNING_KEY" -hex | awk '{print $NF}')
curl -i -X POST -H "X-Feed-Signature: sha256=$signature" "$TRIGGER"
```

Expect 202 before delivery. Test URL and filename overrides together, default restoration on next change, unchanged no-rename, altered signed bytes, malformed input, rotation and pause. In a fresh window send 31 calls across two clients within a minute. Expect 429 on the last and no extra run.

5. Test empty, exact and wildcard internal lists, proxy use, changed resolution, foreign redirects and five versus six hops with fixture request records. Verify prohibited destinations receive no request and foreign sites receive no auth. Test announced, absent and understated lengths, parallel imports and feeds, failed and unchanged bytes, midnight rollover and seven-day cleanup. Compare usage with actual bytes. Interrupt a worker, exhaust owner quota, lock the target and toggle each switch mid-run. Verify no partial file, duplicate publication or excess usage. Raise and lower minimum interval and check scheduled suspension independently of manual refresh.
6. Compare Activity, notices and audit to the contract for every cause, including sensitive query and sign-in fixtures. Require zero unauthorized publications, excess transfers and secret disclosures. Verify opt-out suppresses collection and opt-in exports aggregates only. Simulate DST transitions and measure due-to-queue delay over seven days (95% within five minutes).
7. Observe ten beta users importing unaided (at least nine within one minute) and ten members repairing a path (at least nine unaided). At 90 days compare repeated uploads over 50 MB in the same folder by name within 48 hours against all uploads over 50 MB on opted-in instances. Target below 4% from about 11%.
