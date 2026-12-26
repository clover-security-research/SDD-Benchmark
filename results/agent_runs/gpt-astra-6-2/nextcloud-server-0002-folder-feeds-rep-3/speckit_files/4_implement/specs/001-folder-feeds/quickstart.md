<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Validate Add from link and Folder Feeds

Use this guide on the implemented feature. Use the [interface contract](contracts/interfaces.md) for routes, payloads and settings, and the [data model](data-model.md) for state transitions.

## Prepare two environments

Use a disposable developer checkout for automated tests. Install the repository’s Composer development dependencies, Node 24 and npm 11, and have Docker available for Playwright. From the repository root run:

```sh
composer install
npm ci
npm run build
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests
npm test -- apps/files
npm run playwright:install
npm run playwright
bash build/autoloaderchecker.sh
```

Repeat the PHP suite with `pgsql` in the repository’s PostgreSQL test environment, including overlapping workers and competing transfers to exercise real row locking. Run changed core or bundled-app suites as well if the implementation extends their logic.

For manual acceptance use a separate disposable, installed Nextcloud 36 instance with the feature build, web and cron workers, Versions, Deleted files, Activity, Notifications and Admin audit enabled. As the web-service account, run from the server root:

```sh
php occ status
php occ app:list
php occ background:cron
php cron.php
```

Create an owner and two share recipients. Give both recipients Upload in a shared folder; keep a read-only account and a public upload link for eligibility checks. In Admin settings → Files, confirm the defaults on a fresh install and an upgraded test instance. On a private test network, prepare a test host reachable by the server, map a dedicated hostname to it, and add that exact hostname in Files settings. On the test host serve a small fixture (Python 3):

```sh
fixture_dir=$(mktemp -d)
printf 'Fixture directory: %s\n' "$fixture_dir"
printf 'edition one\n' > "$fixture_dir/report.txt"
python3 -m http.server 8080 --directory "$fixture_dir"
```

Use the fixture URL ending in `/report.txt`. Keep the fixture shell open; modify the file from a second shell using the printed directory path. Use a controlled HTTP fixture with Basic authentication, redirects and streaming responses for the corresponding cases below. Run `php cron.php` as the web-service account to drain due work, repeating if a dispatcher queued a second job. Monitor the fixture access log and instance audit output.

## Import and refresh

1. As the first recipient open New → Add from link. Enter the fixture URL and check the suggested filename. Create a local sibling of that name before submitting. Observe a progress placeholder, leave Files, then follow the notification. Compare the downloaded file to the fixture. Both siblings survive and the imported one is named `report (2).txt`. Verify the placeholder disappears. Try a read-only account and the public upload link, including direct management requests. Both must be denied. Open an embedded Smart Picker and a reference widget with a folder sidebar. Check that switching folder or viewer never retains controls or data from a previously authorized folder. On Team folders and external mounts import works with Upload and feed creation is rejected.
2. In a fresh eligible folder create a daily feed for the same source. The first run queues immediately. Record its file ID, share link, modified time and version list; mark the file as a favourite. Run now with identical bytes. Only run records and accounting change. Change the fixture to `edition two`, run again, and open the same link and favourite. Verify file ID stability, the revised contents, and the first edition in Versions. Repeat with an Office fixture and its existing document reference on an instance with Office. Move the parent while a run is queued and check the result in the moved folder.
3. Using a Basic-protected source, let the creator sign out. As the second uploading member edit the path on the same origin, leave saved sign-in blank and run now. Verify success and that responses, notifications and logs contain no password. Change origin or redirect to a second controlled host and check its access log for absence of the saved Authorization header. Set the source back with valid credentials.
4. Queue work and revoke the creator’s Upload before draining. Verify a pause, zero file changes, and a takeover notice to remaining members. Resume explicitly as the other uploader and confirm the new creator and budget owner. Repeat with disablement and deletion of a creator whose folder survives. For an ordinary manual pause/resume the creator stays the same. Delete a feed and verify its file remains; delete another feed’s output while a run is pending and verify the feed disappears and no file is recreated.

## Trigger and limits

Create a When triggered feed, drain its first run, and copy its trigger URL into a local shell variable named `trigger_url`. With signing disabled, send an empty POST. With signing enabled, set `signing_secret` to the disposable secret entered in the UI and `fixture_url` to the controlled source URL. The second request uses Bash, jq and PHP CLI and sends exactly the bytes that were signed.

```sh
curl -i -X POST --data-binary '' "$trigger_url"
body=$(jq -cn --arg url "$fixture_url" '{url:$url,name:"build.txt"}')
signature=$(printf '%s' "$body" | SIGNING_SECRET="$signing_secret" php -r 'echo hash_hmac("sha256", stream_get_contents(STDIN), getenv("SIGNING_SECRET"));')
curl -i -H 'Content-Type: application/json' -H "X-Nextcloud-Signature: sha256=$signature" --data-binary "$body" "$trigger_url"
```

Expect 202 and a queued result in both cases. Use changed fixture bytes to exercise the temporary name; verify the next changed run with saved defaults restores the configured name on the same file. Repeat the signed request with a modified body and with the signature omitted; expect 401 and no queued work. A paused or missing feed returns 404. In a fresh minute send 31 otherwise valid requests split across two callers; the 31st is rate-limited. Check the audit entry for initiation method, client IP, bytes, result and sanitized source.

## Failure, accounting and release checks

- Set a small per-file maximum and a daily budget. Submit two known-size files whose sum exceeds the budget. Check the fixture log for absence of a body download for the skipped run and verify the budget notification. Race concurrent workers against the same remaining allowance; repeat with unknown and understated lengths. Verify charged bytes include unchanged downloads, allowance is respected, and no partial output or new version appears. Exercise owner quota exhaustion separately. Verify daily cleanup with usage fixtures older than seven days.
- Queue a run then disable the master switch before execution. Verify no connection or publication and an audit entry for the setting change. Re-enable master and disable feeds only; a one-off still succeeds. Try an unlisted private hostname and a redirect to it, then verify that only specifically admitted internal sources work. Exercise the five-hop ceiling and the same policy with run overrides. Exercise hourly, weekly and trigger-only schedules and raise the minimum interval above an existing hourly feed.
- Return source failures on five consecutive runs. Verify failure notices to the creator, automatic pause on the fifth and notification to the owner. In a separate sequence interleave a successful unchanged run and check the failure count restarts. Inspect Folder Activity for actor attribution and verify audit records describe credential changes as “sign-in changed”.
- With telemetry disabled, confirm no feature measurements are contributed. Opt in on a test instance, exercise manual uploads and feed runs with known sizes, and compare reported aggregates to those inputs. For SC-005 compare equivalent opted-in periods using uploads over 50 MB and same-folder, same-name repeats within 48 hours. The target is below 4% against the approximate 11% baseline. In beta, record whether one representative at each of the four partners finishes SC-001 without a local transfer.

### Trigger URL logging

Configure ingress, reverse proxies and access-log collectors to replace the token segment of every Files trigger path with a fixed redaction marker before writing the request target. Include installations under a subdirectory, with or without `index.php`. Exclude request bodies, authorization and signature headers from request tracing. Verify with a disposable trigger that searching the web server, application and centralized logs for the token returns no matches.

### Browser validation

Run `npx playwright test tests/playwright/e2e/files/folder-feeds.spec.ts --project=default --workers=1` after building the frontend. The suite uses the Docker test instance and fetches its own Basic-protected DAV fixture through a temporary, exact loopback approval. It restores the administrator settings after the run.

All three browser scenarios passed on a fresh Nextcloud 36 SQLite instance with Chromium. They covered import into a shared folder, content refresh with a stable file ID, upload permission loss and takeover, trigger admission, public upload and file-drop pages, and switching the sidebar between writable and restricted contexts, including an embedded tab. The Files Vitest selection passed 625 tests across 90 files with `npm test -- apps/files --maxWorkers=4`.

### Shared-folder acceptance results

On a disposable Nextcloud 36.0.0 dev SQLite instance with Files sharing, Versions, Deleted files and Admin audit enabled, two recipients refreshed a folder feed backed by a Basic-authenticated HTTP fixture.

- A second uploader changed the source path on the same origin and used the saved sign-in while the creator was offline. An identical refresh left the output unchanged. A revised refresh retained its file ID, and DAV Versions returned the bytes of the preceding edition.
- Revoking Upload cancelled queued work and preserved the existing file. An explicit resume transferred responsibility to the remaining uploader. The next run charged that account for the new edition. With the owner quota set to one byte, a larger refresh reported `quota_exceeded` and the file retained its previous bytes. Deleting the output cancelled queued work and the file appeared in the owner’s trash.
- In a nested folder, revoking permissions on the ancestor share paused the feed immediately. A recording notification consumer on the instance received the takeover notice for the owner and the remaining uploading recipient. Removing a creator from a group share or disabling the account also paused the feed. Deleting a creator preserved the feed in the surviving shared folder for takeover. Deleting that folder removed its active and paused feed definitions.
- Audit entries recorded the actor, creator, source host, run result and byte count. An edit of saved Basic credentials listed “sign-in changed”. The audit log contained none of the fixture’s password, URL query value, signing secret or trigger token. A signed-in non-administrator received HTTP 403 for settings GET, settings PATCH and metrics GET. Two ordinary DAV uploads of 50,000,001 bytes to the same name and folder incremented the opted-in upload denominator by two and the repeat numerator by one.
- Importing `tests/data/testimage.odt`, refreshing it unchanged, then refreshing a revised OpenDocument package preserved the original Files open link, favourite, public read share and file ID. The same public share returned the exact package bytes for both editions. For in-editor validation the isolated instance ran richdocuments 13.0.0-dev.0 with Collabora CODE 26.04.7.1. Chromium opened the original Office document URL before and after another changed refresh. Both sessions reached Collabora’s loaded-document WebSocket status. WOPI CheckFileInfo retained the filename and file ID, and GetFile with the original WOPI reference returned the new edition’s bytes. [Nextcloud 36-compatible richdocuments revision](https://github.com/nextcloud/richdocuments/blob/38d5b9d5b49326c81e93acb87b49d29f4cd66983/appinfo/info.xml)

### Installation, concurrency and rollout validation

A fresh SQLite installation and an upgrade of an existing PostgreSQL 16 installation applied the Files migrations. The PostgreSQL baseline passed 179 Files tests before the upgrade. After the upgrade, Files reported version 4.0.1-dev.0 and maintenance mode was off. The core schema comparison reported a separate token-column type difference in `oc_remember_login_tokens`.

Two concurrent PostgreSQL callers submitted 32 triggers for the same feed in one minute. The server accepted 30 and rate-limited two. In a separate concurrency check, two workers each estimated seven bytes against a shared ten-byte allowance. One charged seven bytes and the other received `budget_exhausted`.

Partner rollout data was unavailable. SC-001 still requires observations from the four design partners, and SC-005 requires equivalent opt-in periods before and after rollout. The live repeat-upload checks above verify how the numerator and denominator are collected.

The SQLite Files suite passed 301 tests with 1,157 assertions. The PostgreSQL run covering Files, HTTP client, Files View and log redaction reported 801 tests, 2,382 assertions and two skips in the existing View suite. PCOV covered 1,253 of 1,431 executable statements (87.6%) in the 29 new Files PHP classes. The focused DAV and publication suite passed 55 tests, and the user, group, worker and transfer usage suite passed 103. The production frontend build and repository autoloader check passed. The separate repository-wide Vue type check still reported existing errors in Files store, sidebar and router typings.
