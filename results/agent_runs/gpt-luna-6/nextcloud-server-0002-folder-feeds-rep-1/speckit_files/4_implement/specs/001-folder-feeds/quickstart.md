# Quickstart: Validate Add from Link and Folder Feeds

This guide is for implementation acceptance on a live Nextcloud Server 36 instance. It complements automated unit/integration coverage; it does not replace a live check of file permissions, versions, configured background jobs, activity, and audit logging.

## Prerequisites

- A working development Nextcloud instance with the Files and admin-audit apps enabled.
- Background jobs configured to run through Cron, with the system cron invocation active.
- Two signed-in test users, one folder owner and one folder member with add-file permission.
- An administrator account and a non-public HTTP(S) test source you control. The source should provide a stable filename and `Content-Length`, support changing its content, and allow a redirect test.
- A public-share link to the test folder for verifying that public visitors do not see feed controls.
- App passwords for curl-based OCS checks. Keep all credentials and trigger secrets out of shell history and shared logs.

In the Files folder view, the new-file menu contains **Add from link**. The folder panel is titled **Folder feeds** and offers the create, edit, run, pause, resume, and delete controls to signed-in members with add-file permission. Administrator policy controls appear under **Link imports and folder feeds** in the Files admin settings.

Set local shell variables (replace placeholders with the development instance and test account values):

```sh
export NC_URL='https://cloud.example.test'
export NC_USER='feed-member'
export NC_APP_PASSWORD='app-password'
export FOLDER_ID='824'
export TEST_SOURCE='https://downloads.example.test/report.csv'
```

## Inspect a source and add a one-time import

Check the source and proposed filename:

```sh
curl --fail-with-body --user "$NC_USER:$NC_APP_PASSWORD" \
  -H 'OCS-APIRequest: true' -H 'Accept: application/json' \
  -H 'Content-Type: application/json' \
  -d "{\"folderId\":$FOLDER_ID,\"sourceUrl\":\"$TEST_SOURCE\"}" \
  "$NC_URL/ocs/v2.php/apps/files/api/v1/links/inspect"
```

Review the suggested name and then submit an import, choosing a file name if desired:

```sh
curl --fail-with-body --user "$NC_USER:$NC_APP_PASSWORD" \
  -H 'OCS-APIRequest: true' -H 'Accept: application/json' \
  -H 'Content-Type: application/json' \
  -d "{\"folderId\":$FOLDER_ID,\"sourceUrl\":\"$TEST_SOURCE\",\"fileName\":\"report.csv\"}" \
  "$NC_URL/ocs/v2.php/apps/files/api/v1/imports"
```

Poll the returned import ID using `GET /ocs/v2.php/apps/files/api/v1/imports/{importId}` until it succeeds or fails. Confirm the file appears in the target folder and the requester receives an outcome notification. Repeat with an existing `report.csv`; confirm the prior file remains and the fetched file receives the next available `(2)`-style name.

## Exercise feed creation, updates, and shared maintenance

1. In Files, create an hourly feed in the test folder from the controlled source. Verify its first run is queued immediately, then confirm the file appears and its feed list shows the source host, schedule, creator, run result, size, and next run.
2. Change the source body and run the feed. Confirm the same file node is updated and its previous contents appear in version history.
3. Run it again without changing the source. Confirm file modification time and version history do not change.
4. Sign in as the second folder member. Confirm they can inspect, edit, pause, resume, run, and delete the feed while lacking access to stored credential and signing-secret values. Resume it and verify the member becomes responsible for future budget accounting.
5. Create a daily and weekly feed in the instance timezone and verify the displayed next-run time. Configure a minimum interval longer than the selected interval and confirm the schedule is rejected with a useful explanation.
6. Create a triggered feed, copy its URL, and call it from an unauthenticated client. Verify it queues a run. Test a per-run source/name override and confirm saved settings do not change. When signing is enabled, verify a correct HMAC-SHA-256 signature succeeds and a missing/incorrect signature queues nothing. Exceed 30 requests in one minute for a test feed and verify rate limiting.

## Verify policy and access controls

Use a dedicated test instance and safe fixture hosts for these checks:

- Disable link imports and confirm the UI/API refuses imports and starts no transfer. Disable feeds separately and confirm feed actions are unavailable.
- Check an HTTP URL, HTTPS URL, unsupported scheme, disallowed private address, and an administrator-allowlisted internal host. Confirm every redirect destination is revalidated, including redirecting from public to private and between hosts with credentials configured.
- Test a response with a declared size above the limit, no `Content-Length`, an inaccurate size, and a transfer that exceeds the remaining per-user daily budget. Confirm rejected/aborted bytes are accounted, no partial target file becomes available, and the user receives a useful result.
- Remove the member's add permission and disable the responsible user. Confirm feeds pause and folder members are notified with a way to take over. Delete a creator in a folder owned by another user and confirm responsibility transfers to the owner.
- Delete the current feed file and confirm the feed is removed. Rename and move its folder and confirm the feed remains associated with the folder.
- Open the folder through its public share and confirm no import, feed list, management, or trigger-address controls are exposed.
- Inspect folder activity and administrator audit records for import/feed/settings changes and every run result. Verify actor, sanitized source address, transferred bytes, start method, and trigger caller IP are present where required, while credentials, signing secrets, full trigger tokens, and secret URL query values are absent.

## Automated implementation checks

During implementation, add behavior-focused PHP and frontend tests for the validation, scheduling, state, authorization, byte-accounting, and response behaviors above. Run the targeted PHP suite with the repository's configured Nextcloud test runner, then run relevant Files frontend tests. Finish by repeating the live-instance scenarios in this guide with Cron processing enabled; report any cases that could not be exercised on the instance.

## Implementation validation record

The live-instance scenarios were not exercised in the implementation workspace because it has no configured Nextcloud instance (`config/config.php` is absent). PHPUnit tests were not run because the host has no PHP runtime or configured Nextcloud test environment. PHP syntax checks passed in a PHP 8.3 container, and `build/autoloaderchecker.sh` completed successfully in a PHP 8.3 container. Frontend unit tests, lint, and the production build passed from the repository workspace.
