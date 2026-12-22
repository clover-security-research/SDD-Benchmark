<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Live Validation Quickstart

Run after implementation on a disposable Nextcloud instance built from the checkout. Use the web-server account for `occ` and cron. Prepare an owner, a collaborator with Upload permission, a read-only collaborator and a public upload link. Share an owner-backed folder with both collaborators. Use a controlled HTTP fixture with two report bodies, a stable URL, a same-origin override, a Basic or Bearer protected path, a response without Content-Length and an approved redirect. Capture fixture request counts and bytes served. Use a test hostname and add it to the Files internal allowlist if the fixture is privately hosted.

```sh
php occ app:enable files_versions
php occ app:enable activity
php occ app:enable notifications
php occ app:enable admin_audit
php occ background:cron
php occ background-job:list
php -f cron.php
```

Ensure these bundled apps and frontend build assets are installed. Run cron regularly for due schedules and queued work. For targeted jobs, use `php occ background-job:execute <id>` with the ID shown by `background-job:list`. Run worker processes concurrently for the budget case.

## Import and context

1. Upload an existing `report.pdf`. As the collaborator, open **New → Add from link**, paste the fixture URL and submit with the same name. See a pending entry immediately. Run cron and verify a keep-both copy, an actionable notification and the original bytes intact.
2. Exercise an unsafe suggested name, explicit invalid name, rejected address, failed source sign-in and denied storage write. Verify a safe fallback for the suggestion, actionable errors and no incomplete Files entry.
3. Repeat entry and submission checks as the read-only collaborator and public upload visitor. Verify there are no controls and the member API rejects requests. Check the picker and reference contexts for absent controls. Time the successful path with ten design partners for SC-001, excluding queue time.

## Feed lifecycle and versions

1. Create a scheduled feed with **Keep this up to date** as the collaborator and run cron. Confirm an initial file, owner quota charge and next run. Share and favourite the file. Feed changed, identical and changed response bodies on three successive runs. Verify the same file ID and share URL, the favourite and exactly two prior versions.
2. Have the other eligible member edit the source within its origin while keeping saved sign-in. Verify credentials are withheld and **Run now** fetches the revised source. Verify a move or rename of the folder keeps its feed and a rename of the configured filename keeps the file ID.
3. Repeat with lost Upload permission, account disablement and deletion. Verify queued work cannot publish after revocation. Confirm member notices and explicit takeover on resume. Fail five consecutive runs and verify the creator and owner receive pause notices. Verify a successful run resets the streak and a budget skip leaves it alone.
4. Verify explicit feed deletion leaves the file. Recreate with a separate fixture, delete the tracked file or containing folder, and verify removal of the feed. Restore the trashed node and verify the feed stays removed.
5. Exercise overlap on one feed and parallel runs on two feeds. Verify occurrence deduplication, ordered same-feed execution, owner quota and earlier file preservation on collision, storage denial or interrupted transfer. Repeat the file identity and failure scenarios on both local and primary object storage.

## Trigger

Create a trigger-only feed, let its initial run finish and copy its trigger URL. For a feed without signing, submit the saved defaults with an empty body.

```sh
curl -i -X POST "$FEED_TRIGGER_URL"
```

Expect HTTP 202. For an optionally signed feed, follow the raw-body signing contract in [interfaces](contracts/interfaces.md) and verify unsigned and invalid signatures return 401 without queuing. Send a permitted same-origin URL and filename override. Verify the same file is renamed, and its configured name returns on a later successful default run even when bytes are identical. Verify invalid input, pause, 31st admitted call inside one minute, and rotation against the documented response codes.

## Policy and reporting

1. Set small limits in Files administration. Test approved internal access directly and via redirect, and verify denied sources receive no requests. Test an announced oversize response and a no-length response that exceeds the actual limit. Include proxy routing in a deployment with a configured proxy.
2. Submit concurrent imports and feeds charging the same user near the daily limit. Verify actual charged bytes remain bounded, failures and unchanged runs consume downloaded bytes, affected users receive budget notices and there are no partial files. Repeat across the instance-time-zone midnight boundary.
3. Change policy and permissions while a run is held at the fixture. Release it and verify no disallowed write. Test the master switch, feed switch, raised interval and defaults on fresh and upgraded 36 instances. Exercise schedule DST gaps and repeats with a controlled clock in automated tests.
4. Verify folder Activity and the audit sink for each initiation method, setting change and terminal outcome. Check that credentials, full source URLs, signing secrets and trigger capabilities are absent. With telemetry off, verify no new analytics are kept. Opt in, upload two same-name files over 50 MB in one folder within 48 hours and verify the aggregate repeat numerator increments once. Check the remaining aggregate counters from imports and feeds.

## Automated checks

```sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/files/tests
npm run test -- apps/files/src
bash build/autoloaderchecker.sh
```

Include tests for permission and lifecycle changes between enqueue and publish, redirect/authentication policy, accounting and claim races, DST scheduling, token rotation/signing, and frontend visibility and pending-state cleanup. Use database-backed tests for atomic admission and allowance updates.
