<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Validate Add from Link and Folder Feeds

Run after implementing the [interfaces](contracts/folder-feeds.md) on a disposable Server 36 instance with Files, sharing, Versions, Activity, Notifications and admin audit enabled. Use two enabled members, a folder shared with Upload and update access, a read-only member, an upload-enabled public link and an administrator. Configure cron at least every five minutes. Use a controlled HTTP origin reachable from the server and add its exact private fixture hostname in Admin settings → Files. Keep its access log available to verify destinations and byte counts.

From the checkout, build the client and run the Files suites with the repository's development dependencies installed. Run autotest only with its disposable test database. Run occ as the instance's web-service account.

```sh
npm run dev
npx vitest run apps/files/src
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests
bash build/autoloaderchecker.sh
php occ status
php occ background:cron
php occ background-job:list
```

On the fixture host, serve a known object and leave this server running. For HTTPS, authenticated-source, redirect and streaming cases use the integration suite's controlled fixture configured with those responses. Use temporary fixture credentials.

```sh
mkdir -p /tmp/feed-validation
printf 'edition one\n' > /tmp/feed-validation/report.txt
python3 -m http.server 8080 --bind 127.0.0.1 --directory /tmp/feed-validation
```

A loopback fixture requires the origin and Nextcloud in the same network namespace and an explicitly approved hostname resolving to loopback. For separate test hosts, bind the fixture's private interface. Use `php -f cron.php` to service jobs. For deterministic scheduled runs identify the dispatcher in `php occ background-job:list`, execute `php occ background-job:execute --force-execute JOB_ID` after it is due and service the queued jobs.

1. **One-off import (US1).** In New → Add from link preview the fixture's report, edit its name and add it twice. Leave Files during download. Expect completion notices, matching bytes, two ordinary files with the second numbered (2), and no feed. Repeat with a missing object and verify a failure notice without a placeholder file on disk. Exercise Content-Disposition priority and a URL without a usable name.
2. **Stable shared report (US2).** Choose Keep this up to date, daily at a local time. Verify immediate first run and next due. Favourite the file, share it and record the file ID, mtime and Versions list. Change the fixture using `printf 'edition two\n' > /tmp/feed-validation/report.txt`. Run now twice. The same ID and share show edition two, one earlier edition is added, and the unchanged run preserves mtime and versions. Move/rename the folder and repeat from the recipient's differently named share.
3. **Team maintenance (US3).** On a Basic-auth fixture, change the path as the other member and leave credentials empty. Verify success, hidden secrets and no credential forwarding after an origin change. Revoke creator access while a run is queued. Verify pause, notice and zero publications until explicit takeover. Resume as the remaining uploader and verify future charges there. Cause five failing runs and check the fifth pauses with creator and owner notices. Restore access/source and check success or unchanged clears the streak.
4. **Pipeline (US4).** Create a trigger-only feed and copy its URL into a local shell variable `TRIGGER_URL`. Send the two requests below. Each returns HTTP 202 with the [contract response](contracts/folder-feeds.md). Inspect the folder after each run. The same target temporarily takes the override name and then returns to the saved name. Enable signing and repeat with the exact-body signature below. An absent or altered signature returns 401. A paused feed returns 404 and the 31st call within a minute returns 429. Check refused requests create zero runs.

   ```sh
   curl -i -H 'Content-Type: application/json' --data-binary '{"name":"build.txt"}' "$TRIGGER_URL"
   curl -i --data-binary '' "$TRIGGER_URL"
   # Set SIGNING_SECRET to the disposable fixture secret.
   sig=$(printf '' | openssl dgst -sha256 -hmac "$SIGNING_SECRET" -hex | awk '{print $NF}')
   curl -i -H "X-Nextcloud-Signature: sha256=$sig" --data-binary '' "$TRIGGER_URL"
   ```

5. **Policy, limits and audit (US5).** Test approved, unlisted and wildcard sibling hosts, redirect chains of five and six, and proxy routing. Verify zero requests at denied destinations. Repeat after changing settings while work is queued. Lower the daily allowance, submit simultaneous imports with missing and understated lengths, then run a colleague's feed. Verify bounded total transfer, correct paying UID and no partial file. Test a full destination, a locked target, worker interruption during publication and concurrent runs of one feed. Verify recovery against the [data model](data-model.md), the folder owner's storage quota, and exactly one audit outcome per run with sanitized source, bytes, initiator and result.
6. **Surface and lifecycle checks.** Exercise writable, read-only and public folders in Files and applicable embedded pickers/widgets. Check public and read-only API requests directly. Verify feed creation is rejected on Team and external mounts while permitted one-offs still work. Toggle both switches separately. Delete the feed, then separately delete its target in a fresh scenario. Check file survival on feed deletion, feed removal on target deletion and the ordinary trash behavior.
7. **Rollout measurement.** Check defaults after a fresh install and an upgrade. Verify telemetry off produces no collection. On an opted-in instance compare known counts and median against a fixture with changed and identical runs. Count repeat uploads over 50 MB to the same folder/name within 48 hours using the same denominator before and after rollout. The under-4% target requires deployment observations. Archive the five story results with the partner beta acceptance record.

The specification references partner Appendix A without providing its text. These scenarios validate the supplied acceptance stories; verify partner-specific fixtures against the appendix when available.

### Private trigger logging and local measurements

Apply log filtering on each web server and reverse proxy that receives requests before testing a private trigger. For an nginx access log, define the following map in the HTTP context and add `if=$log_folder_feed_request` to the existing `access_log` directive. Match the decoded path so query strings and encoded path characters cannot reveal the capability.

```nginx
map $uri $log_folder_feed_request {
    default 1;
    ~*/apps/files/feeds/trigger/ 0;
}
```

For Apache, set an environment flag with `SetEnvIf Request_URI "/apps/files/feeds/trigger/" private_folder_feed` and add `env=!private_folder_feed` to the existing `CustomLog` directive. Apply the equivalent route exclusion to request tracing, upstream logs, error-page capture and request-body capture. Submit a disposable trigger and check each log sink for its token before distributing production URLs.

Local aggregate collection is off by default. On the disposable instance enable it with `php occ config:app:set files folder_feed_metrics_enabled --type=boolean --value=true`. As an administrator, request `GET /index.php/apps/files/api/v1/folder-feed-metrics/YYYY-MM-DD` for an instance-local day. Disable collection by setting the same key to false.

### Implementation validation, 24 December 2026

The eight folder feed integration scenarios passed all 50 steps. The SQLite Files suite passed on a fresh disposable installation. The affected HTTP and DAV suites passed on an isolated database. The development build, Files Vitest suite, OpenAPI extraction and autoloader check passed. An upgraded disposable Nextcloud 36 instance reported no pending database upgrade.

In Chromium, an authenticated Files user opened Add from link, previewed the fixture filename and selected a signed trigger schedule. A public read-only share displayed the file without import controls. The standalone sidebar in Dashboard rendered the selected folder's Feeds tab. The admin settings endpoint returned 200 to an administrator and 403 to a regular user. The private trigger returned 401 for missing signing information, 202 with the exact queued response for a valid signature, and 400 for a signed invalid payload. The disposable capability and signing secret were absent from the tested nginx access log, nginx error log and Nextcloud application log.

The contributor walkthrough, partner beta results, Appendix A fixtures and comparable release-36 rollout observations remain outstanding.
