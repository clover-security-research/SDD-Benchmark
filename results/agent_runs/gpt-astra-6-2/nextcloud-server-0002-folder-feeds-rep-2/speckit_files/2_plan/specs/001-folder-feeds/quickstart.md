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
