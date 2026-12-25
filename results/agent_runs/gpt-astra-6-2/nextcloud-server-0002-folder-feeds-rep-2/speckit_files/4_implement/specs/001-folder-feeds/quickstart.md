<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Validate Add from Link and Folder Feeds

Run after implementation on a disposable Nextcloud 36 instance. Use the repository's PHP/Composer dependencies, Node 24, npm and Docker for Playwright. Prepare the Files, Versions, Activity, notifications and admin audit apps, cron, an owner, two upload-capable members, a read-only recipient and an upload-enabled public link. Use a separate disposable checkout/database for autotest. Record both the server and app versions.

```sh
npm ci
npm run build
build/autoloaderchecker.sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/files/tests
npm test -- apps/files/src
npm run playwright:install
npm run playwright
```

Run the new core HTTP and Files storage PHPUnit cases as well. On the live instance enable cron with `php occ background:cron`; invoke `php -f cron.php` as the web-service account when advancing queued work. Use two workers for contention tests.

## Prepare a controlled source

On a host reachable by the Nextcloud worker, serve a directory containing only test fixtures. Set its exact hostname in Admin settings → Files if it resolves privately. Set SOURCE to the served report URL.

```sh
fixture_dir=$(mktemp -d)
echo edition-one > "$fixture_dir/report.txt"
python3 -m http.server 8080 --bind 0.0.0.0 --directory "$fixture_dir"
```

Use a controlled HTTP fixture in the integration suite for redirects, auth, attachment names, chunked/slow or interrupted bodies and inaccurate lengths. Give the tests a controllable clock and barriers before body reads and final publication.

## Acceptance scenarios

| Exercise | Expected observations |
| --- | --- |
| Create report.txt in the destination. Use New → Add from link, accept the preview, confirm, then navigate away. Repeat with a missing source. | Progress appears while queued. Success notification opens report (2).txt; original survives. Failure notification explains the reason; no partial file or feed exists. Repeat in a shared destination and authenticated embedded folder context. |
| Create a daily feed, share and favourite its first file and record file ID, mtime and version count. Run once unchanged. Replace fixture bytes and run again. Move the containing folder and repeat. | Immediate first run, next due shown in saved zone. Identical bytes preserve mtime and versions. Changed bytes yield one additional prior edition accessible in Versions; ID, favourite and share survive. Check hourly/weekly due calculations and DST in clock-driven tests. |
| On an authenticated source have a second member edit the path on the same origin with blank credentials, then Run now. Exercise replace, clear and cross-origin edits. Inspect Activity, API responses and audit. | Saved auth works without disclosure. Cross-origin requests omit original credentials. Activity names editor; audit records changed fields only. Read-only and public visitors lack controls and direct route access. Team and external mounts permit eligible one-offs only. |
| Revoke creator Upload, disable creator, then delete creator in separate surviving folders. Queue a run before each change. Resume as another member. Manually pause and resume a separate healthy feed. | Neither the queued nor due run publishes; eligible members receive reason and takeover. Resume names the new creator and charges them. Manual resume preserves creator. Delete target during download and verify no late replacement. |
| Create a triggered feed. Copy its URL to TRIGGER. Run the commands below; then enable signing. Exercise unsigned, wrong-signature and correctly signed exact-body requests, including an empty body. Send 31 valid requests inside one minute from two clients. | Initial creation already queued a run. Accepted requests return 202; override and subsequent default name affect the same file. Occupied rename fails without overwrite. Signed rejects return 401, over-limit 429, paused or missing feed 404. |
| Set a small file limit and budget. Start two runs for one creator simultaneously; repeat with unknown lengths, unchanged bytes, interruption and a transfer over midnight. Lock the file, exhaust owner quota and force five consecutive source failures. | Announced oversize is refused before body download; unknown size is bounded during streaming. Daily actual charges include failed/unchanged reads. Combined usage stays within cap. Previous edition survives each failure. Fifth failure pauses and notifies creator and owner; success/unchanged resets the count. |
| Change host allowlist, minimum interval, master and feed switches while work is queued and again before publish. Try five and six redirects and a slow valid transfer. Exercise the configured proxy. | Only approved actual destinations connect. The sixth redirect fails. The connection timeout does not truncate a healthy slow body. Short schedules suspend; feed-only disable permits one-offs. Neither switch allows a disabled result to publish. Other HTTP clients retain their original policy. |
| Compare disabled and opted-in metrics after a successful repeat upload over 50 MB and changed/unchanged feeds. Run daily cleanup with records aged eight days. | Aggregate counts, median, unchanged share and repeat-upload numerator/denominator match the fixture. No personal labels or secrets. Old usage expires. Audit identifies admin, user, scheduler and trigger client actions. |

```sh
curl -i -X POST "$TRIGGER"
curl -i -H 'Content-Type: application/json' --data-binary "{\"url\":\"$SOURCE\",\"name\":\"build.txt\"}" "$TRIGGER"
```

For the second command, use a URL without JSON metacharacters or generate the JSON with a serializer. Test upgrade defaults from 35 as well as a clean 36 installation. At beta, have one representative from each of four design partners complete the first scenario and identify the copy from the notification. Assess the quarter-long SC-005 outcome after general availability. See the [interface contract](contracts/interfaces.md) and [data invariants](data-model.md) for assertions.

## Implementation checkout

Prepared disposable SQLite and PostgreSQL 16 installations of server 36.0.0.3 with cron, Files 4.0.0-dev.0, Versions 3.0.0-dev.0, Activity 9.0.0-dev.0, Notifications 9.0.0-dev.2 and admin audit 3.0.0-dev.0. Each has an admin-owned Reports folder with two upload-capable members, one reader and a public upload link. This records environment preparation only.

Serve the integration fixture with `php -d output_buffering=0 -S 127.0.0.1:8080 build/integration/features/bootstrap/folder-feed-source.php`. Use /report.txt, /attachment, /head-refused, /redirect/5, /slow, /unknown-length or /interrupted. The /basic endpoint accepts fixture/password and /bearer accepts fixture-token.

Exercised the access service against the Reports share on both databases. The owner and an upload-capable recipient resolved the folder under their own mounts. The read-only recipient received NotPermittedException. Run the focused service suite with the tests/bootstrap.php bootstrap.


## Implementation verification

The server ran PHP 8.5.14 with Files 4.0.0-dev.1. A separate SQLite installation upgraded from 35.0.4.3 to 36.0.0.3. The upgrade installed the feed tables and registered the timed jobs. The general schema check also reported differences in the system-tag ID and two indexes on jobs and federated invites.

| Exercise | Observed result |
| --- | --- |
| Import into a writable share | The attachment preview supplied `drawing.dxf`. The OCS notification included the actual filename and a link to its numeric file ID. The reader received 403 for management. A non-admin received 403 for instance settings. |
| Concurrent initial publication | Two workers saved `simultaneous.txt` and `simultaneous (2).txt` with distinct IDs. |
| Stable identity and Versions | File 66 remained a favourite. Its public link returned the first edition on creation and identical refresh. Identical bytes preserved the modification time and version count. Changing the source updated that same link, preserved ID 66 and added exactly one prior edition. |
| Signed trigger and admission | A missing signature returned 401 and a signed empty body returned 202. A name override renamed file 51 for one run. The following ordinary invocation restored its default name on file 51. Two clients together received 30 acceptances within a rolling minute and 429 for subsequent requests. |
| Folder identity and saved sign-in | A colleague repaired a basic-auth source after the folder moved, leaving the password fields blank. The refresh succeeded. Deleting the bound target during a slow download retired its feed and left the target absent. |
| Authority and switches | Revoking upload permission, disabling the creator and deleting the creator each paused a surviving feed. Resume after disablement required confirmed takeover. Disabling the master switch between enqueue and execution cancelled the import without a published file. |
| Failure handling | Five interrupted transfers paused the feed. An announced oversize file failed with zero bytes read. Two concurrent unknown-length imports under a 15-byte allowance charged 15 bytes total, published one copy and skipped the other. |
| Transport | Five redirects succeeded and six were refused. A cross-origin destination that refuses Authorization accepted the redirected authenticated transfer. A 31-second response completed. HTTP proxy traffic used the validated numeric destination. A trusted TLS fixture with a hostname certificate imported successfully. |

The browser test covers the Files New menu and a source with no suggested filename. The component tests cover stale previews, folder-scoped progress, eligibility in pickers, write-only signing controls and takeover. Repeat the live scenarios as a human contributor before submission. Maintainer review, the four-partner beta observations and the first full GA-quarter measurement require external participation or elapsed deployment time.

On both installations, recovery of a persisted publication intent reused the bound file (ID 66 on the fresh installation and 5118 after upgrade) with zero additional bytes read. Exhausting the owner’s quota prevented replacement and preserved the existing edition. Disabling recurring feeds during a transfer cancelled that refresh while a one-off import remained available. A separate HTTPS import through the configured HTTP proxy also succeeded.

The production build and autoloader check passed. The PHP suites ran 801 tests on each of SQLite and PostgreSQL 16, with two existing storage-exception cases skipped on each database. Vitest passed 361 tests across 48 files. All five Chromium tests passed against a running server, covering existing Files New menu behavior and the folder-feed import dialog.
