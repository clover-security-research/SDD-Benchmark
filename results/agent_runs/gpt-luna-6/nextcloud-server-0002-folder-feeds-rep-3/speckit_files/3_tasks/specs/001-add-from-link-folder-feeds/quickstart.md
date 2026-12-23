# Quickstart: Validate Add from Link and Folder Feeds

This guide is for implementation validation on a disposable Nextcloud 36 development instance. The feature is not implemented by the planning step, so execute these scenarios after the implementation tasks are complete. Keep the instance's Files cron/background job runner enabled.

## Prerequisites

- A Nextcloud 36 checkout with the Files app enabled and database migrations applied.
- A test user with a writable ordinary Files folder and a second user with upload access to that same folder.
- A separate user without upload permission and a public-link share for authorization checks.
- A controllable HTTP(S) source that can serve small files, return Content-Disposition, change response bytes, redirect between test hosts, require Basic or bearer authentication, delay/fail, and advertise or stream over the configured size.
- Admin access to configure the feature and internal-host allowlist.
- Browser access to the Files app and a configured Nextcloud cron runner.

Run focused server and frontend suites after their implementation:

    NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Service/LinkImportServiceTest.php
    NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Service/FolderFeedServiceTest.php
    npm run test -- apps/files/src
    npx playwright test tests/playwright/e2e/files/folder-feeds.spec.ts

Use the repository's normal test runner configuration if a focused path needs a dedicated PHPUnit suite argument. These commands are illustrative validation commands for the planned suites and are not run by this planning step.

## Scenario A: One-time import

1. Sign in as the writable-folder user and open the target folder in Files.
2. Start Add from link, provide the test source URL, and check that the source filename is suggested. Repeat with a response that has no usable filename; verify the URL path fallback and editable name.
3. Import the file and verify a pending item appears, progress advances, the completed file appears, and the requester receives a success notification.
4. Import again with the same selected name. Verify the original file is unchanged and the new content uses the numbered keep-both name.
5. Repeat with invalid scheme, unreachable source, unsupported credentials, disallowed host, redirect to a disallowed host, announced over-limit content, and a stream that crosses the size limit. Each must fail with a useful notification and publish no file.
6. Import with Basic and bearer credentials. Verify the source receives them only at the allowed origin and the UI/API never returns saved values.

Expected result: valid content is published through the Files API; invalid transfers leave no partial file; actual bytes, status, and safe failure details are visible only to the requester.

## Scenario B: Recurring folder feed

1. Create a feed in an ordinary Files folder with hourly schedule and a small source file. Verify the initial run starts immediately and the feed displays its name, source host, responsible user, latest result, and next run.
2. Change source bytes and run manually. Verify the same file ID and links remain, the old content appears in version history, and the new content is current.
3. Run again without changing bytes. Verify no write occurs and no additional version is created.
4. Create daily and weekly schedules and verify local timezone schedule calculation and administrator minimum interval.
5. Create a trigger-only feed and verify the authenticated feed detail view provides its trigger URL. Pause it and verify queued or new runs cannot publish.
6. Cause five consecutive failures. Verify the feed pauses and the creator and folder owner are notified.

Expected result: each feed remains bound to the same file node, runs do not overlap, unchanged bytes create no version, and the five-failure policy pauses the feed.

## Scenario C: Team management and lifecycle

1. Create a feed as the first folder member. Sign in as the second upload-capable member and list, edit, run, pause, resume, and delete that feed.
2. Edit without entering credentials and verify the prior source authentication remains active but is never displayed. Clear credentials explicitly and verify the next request is unauthenticated.
3. Revoke upload permission, then attempt each API operation and wait for an already queued run. Verify requests are denied and the worker cannot publish.
4. Move or rename the folder and verify the feed still targets the same node. Delete the managed file and verify the feed is removed.
5. Disable or delete the responsible account and verify pause/transfer responsibility behavior.

Expected result: every operation is authorized from current folder membership, and lifecycle actions preserve or remove associations as specified.

## Scenario D: External trigger and admin controls

1. Configure an internal test hostname in the admin allowlist and create a trigger feed for it. Verify an unlisted private hostname, a redirect to it, and a per-run override to it are blocked.
2. Trigger without a configured signing secret and verify HTTP 202 plus one queued run. Configure a signing secret and submit valid, missing, invalid, expired, and replayed signatures.
3. Submit 31 trigger requests within a rolling minute. Verify the excess request is rejected and does not create a run.
4. Change max size, daily budget, minimum interval, feeds switch, and master switch. Verify values are enforced by workers, not only hidden in the UI, and each policy update is audited.
5. Inspect folder activity, admin audit, notifications, logs, and opt-in usage output. Verify source URL userinfo and all credential/signing material are absent; trigger audit includes the caller address; reporting remains disabled without opt-in.

Expected result: triggers cannot bypass source, budget, or rate policy; admin controls apply to in-flight queued work; records contain required metadata and no secret values.

## Live-instance check

On the disposable instance, verify that a successful changed feed update preserves an existing file version and that a failed or over-budget transfer never partially replaces the current file. Record the server version, storage backend, cron mode, and exact scenarios exercised when reporting validation.
