# Quickstart: validating Add from link and Feeds

Prerequisites: a dev instance of this branch (`occ maintenance:install`, `files` app enabled, cron or `occ background-job:worker`), two users `alice` and `bob` (`occ user:add`), a folder `Reports` owned by alice and shared with bob with Upload permission, and a local test source, e.g. `python3 -m http.server 8099` in a scratch directory containing `report.txt` (this is a private address, which is useful for the internal-hosts checks).

Contracts: [feeds-api.md](./contracts/feeds-api.md), [trigger-endpoint.md](./contracts/trigger-endpoint.md), [admin-settings.md](./contracts/admin-settings.md). Entities: [data-model.md](./data-model.md).

## 0. Automated checks
```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Service/Feeds
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Controller
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/BackgroundJob
composer run psalm && composer run cs:check
build/autoloaderchecker.sh && build/openapi-checker.sh
npm run test -- apps/files && npm run lint
```

## 1. Add from link (US1)
1. As alice open `Reports` → New → *Add from link*; enter a public `https://…` file URL.
   Expect: address accepted immediately, name suggested, after **Add** a placeholder, then the file and a notification.
2. Add the same URL again → saved as `name (2).ext`.
3. Enter `ftp://x` and `http://127.0.0.1:8099/report.txt` → "This address can't be reached from Nextcloud".
4. Set max file size to 1 MB, add a larger file → refused before transfer.

## 2. Internal hosts (US5)
1. With an empty internal list, the `localhost:8099` URL is refused.
2. Add `localhost` to *Internal hosts* → the link works; `127.0.0.2` still refused; a redirect from an allowed host to a non-listed private address fails the run.

## 3. Scheduled feed (US2, US3)
1. As alice create a feed with *Keep this up to date* hourly on `http://localhost:8099/report.txt`: first run starts immediately and creates the file.
2. Edit the source file, press **Run now** → file updated in place, a version appears, same file id (existing share link keeps working). Run again unchanged → status "unchanged", no new version.
3. As bob open the Feeds tab: see/edit/pause/resume/run/delete; change only the URL on a feed with saved credentials → credentials are not sent to the new host (check the source's access log).
4. Make the source return 500 and run five times → feed paused, alice and the folder owner notified.

## 4. Trigger (US4)
```bash
URL='https://<host>/index.php/apps/files/feeds/trigger/<token>'
curl -i -X POST "$URL"                                         # 202 {"run":"queued"}
BODY='{"name":"build.txt"}'; SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac '<secret>' -hex | sed 's/^.* //')
curl -i -X POST -H "X-Nextcloud-Signature: sha256=$SIG" -d "$BODY" "$URL"   # signed feed: 202
curl -i -X POST -H 'X-Nextcloud-Signature: sha256=00' -d "$BODY" "$URL"     # 401, no run
curl -i -X POST -d '{"name":"../x"}' "$URL"                                # 400
```
Pause the feed → `404`. 31 calls within a minute → `429`.

## 5. Lifecycle, Activity, audit (US6, US7)
1. Remove bob's share (bob created a feed) → within 5 minutes the feed is paused and members get the "was paused because … no longer has access" notification; alice resumes → alice becomes creator.
2. `occ user:disable bob` → his feeds pause. `occ user:delete bob` → feeds in alice's folders move to alice.
3. Delete a feed's file → feed disappears.
4. Check the folder Activity stream and `data/nextcloud.log` (admin_audit enabled): one entry per action/run, credential edits read "sign-in changed", no secret or userinfo anywhere (`grep -i password`).

## 6. Public/embedded contexts
Open a public share link of `Reports` → no *Add from link* entry, no Feeds tab; direct `POST /feeds` with a share token is rejected. Team folder and external storage folders: entry hidden, API returns `unsupported_mount`.
