# Quickstart: validating Add from Link and Folder Feeds

**Feature**: `001-folder-feeds` | **Plan**: [plan.md](./plan.md)

This is a run guide for proving the feature end-to-end on a development instance. Endpoint and payload details are in [contracts/](./contracts/), and fields and states are in [data-model.md](./data-model.md).

## Prerequisites

- A Nextcloud 36 dev checkout of this repository, installed (`occ maintenance:install`), with `files_versions`, `files_sharing`, `admin_audit` and `notifications`/`activity` enabled.
- Frontend built: `npm ci && npm run build` (or `npm run dev`).
- Background jobs in cron mode: `occ background:cron`, and run jobs with `php cron.php` (or `occ background-job:worker`).
- Users `alice` (folder owner), `bob` (edit share), `carol` (read-only share), and a group `lab` containing `bob`.
- A source server reachable from the instance. Use a local one: `mkdir /tmp/src && echo v1 > /tmp/src/report.pdf && python3 -m http.server 8999 -d /tmp/src`. It is on loopback, so add `localhost` to the internal hosts list (scenario 6 shows it is refused first).

## Automated tests

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Feed
NOCOVERAGE=0 ./autotest.sh pgsql  apps/files/tests/Feed      # atomic budget / run claim
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Controller
npm run test -- apps/files/src/newMenu apps/files/src/components/AddFromLink apps/files/src/components/FeedsTab
build/autoloaderchecker.sh && build/openapi-checker.sh && composer run psalm
```
Expected: all green; `openapi.json` unchanged after regeneration.

## Scenarios

| # | Story | Steps | Expected |
|---|---|---|---|
| 1 | US1 | As alice in `/Docs`: New → Add from link → `http://localhost:8999/report.pdf` → Add | Placeholder with progress, then `report.pdf` (content `v1`); notification "report.pdf is ready" |
| 2 | US1 | Repeat 1 | `report (2).pdf` created, original untouched |
| 3 | US1 | Paste `ftp://x/y`, `https://u:p@example.org/a`, `http://127.0.0.1:8999/report.pdf` (127.0.0.1 not listed) | Rejected inline; refused also via `POST /links` |
| 4 | US1 | `occ config:app:set files feeds_max_file_size --value=1048576 --type=integer`, then add a 2 MB file (with and without `Content-Length`, e.g. via a chunked endpoint) | Refused/aborted; no file and no `.part` in folder; failure notification |
| 5 | US2 | Add link with *Keep this up to date*, daily at now+2 min; run cron | First run immediately; file present. `echo v2 > /tmp/src/report.pdf`; after the due time + cron: same file ID, content `v2`, version `v1` listed; public share link of the file serves `v2`. Run again unchanged → no new version |
| 6 | US6 | Remove `localhost` from internal hosts; *Run now* | Run fails with address refused; after 5 failures the feed pauses and alice is notified |
| 7 | US3 | Share `/Docs` with bob (edit) and carol (read). As bob open Feeds tab, change URL path, Run now | bob sees feed, no secrets (`has_credentials` only); sign-in kept; run result shown. carol: no tab; `GET /folders/{id}/feeds` → 403 |
| 8 | US3 | As bob change URL host | Form warns, response `credentials_cleared: true` |
| 9 | US4 | Create triggered feed; `curl -X POST <trigger_url>`; with body `{"url":"http://localhost:8999/other.pdf"}`; with a different host; with bad token; 31 calls in a minute | 202 `{"run":"queued"}`; override used once; 400 for other host (no request in server log); 404 identical for bad token/paused; 429 after 30 |
| 10 | US4 | Set signing secret; call without/with signature (see [trigger contract](./contracts/trigger-endpoint.md)) | 401 then 202 |
| 11 | US5 | bob creates a feed; unshare `/Docs` from bob | Feed paused, alice notified with the "no longer has access" text; resume as alice → creator alice |
| 12 | US5 | Share via group `lab`; bob creates a feed; `occ group:removeuser lab bob` | Paused immediately or at next run; no write as bob |
| 13 | US5 | `occ user:disable bob` / `occ user:delete bob` | All bob's feeds paused, members notified |
| 14 | US6 | Set budget 1 MB (`feeds_daily_budget`), run a 2 MB feed | Skipped/aborted with `budget_reached`; notification once |
| 15 | US6 | Switch off *Allow add from link* | Menu entry gone; OCS 403; scheduled/manual runs dropped; trigger 404 |
| 16 | US7 | Check Activity for `/Docs` and `data/audit.log` | Entries for each action; "sign-in changed" without values; run entries with redacted URL and start mode |
| 17 | Edge | Delete the feed's file | Feed removed. Rename `/Docs` → feed still runs |
| 18 | Edge | Team folder / external storage folder | *Keep this up to date* not shown; `POST /links` with `keep_up_to_date` → 403 |
| 19 | Edge | Public share link with upload | No *Add from link*; OCS calls → 401 |

## Manual check by the contributor

AGENTS.md requires the human contributor to repeat at least scenarios 1, 5, 7, 9, 11 and 15 on their own live instance before opening the PR.

Steps for that re-run:

1. Build the frontend (`npm ci && npm run build`), enable `admin_audit`, set `loglevel` to 1 to see the audit entries, and start the source server from *Prerequisites*.
2. As admin, open *Administration settings → Basic settings → Add from link and feeds* and add `localhost` to the internal hosts.
3. Walk through scenarios 1, 5, 7, 9, 11 and 15 in the browser (Files app, *New* menu, sidebar *Feeds* tab) and with `curl` for the trigger URL, running `occ background-job:worker --interval=0 'OCA\Files\BackgroundJob\RunFeedJob'` after each action that queues a run.
4. Check the notifications, the Activity stream of the folder and `data/audit.log` after each scenario.

## Results of the implementation run (2026-12-12)

Run against a SQLite dev instance from this working tree (`build/integration/run.sh files_features/feeds.feature`: 32 scenarios, 372 steps, all passed; plus a scripted `curl`/`occ` check for scenarios 13 and 16). Browser-only parts were not exercised by the agent and are part of the contributor's manual re-run.

| # | Result | How |
|---|---|---|
| 1 | ✅ API: queued, stored, progress `done` | Behat "adding a file from a link stores it in the folder"; dialog and placeholder only in Vitest |
| 2 | ✅ `report (2).txt`, original untouched | Behat "numbered name" |
| 3 | ✅ `ftp://` and unlisted `localhost` refused with `field: url` | Behat; userinfo URLs in unit tests |
| 4 | ✅ `failed_too_large`, no file left | Behat "files above the maximum size are not stored" |
| 5 | ✅ Same file id, one new version; unchanged run adds none (`unchanged`) | Behat; public share link not checked |
| 6 | ✅ Paused with `failures` after 5 failed runs; run now → 409 | Behat "a feed pauses after five failed runs" (404 source instead of a removed host) |
| 7 | ✅ Edit share manages, CREATE-only and read-only shares get 403; no secrets in responses | Behat permission matrix and "secrets are never returned"; Feeds tab visibility only in Vitest |
| 8 | ✅ `credentials_cleared` on origin change | Unit tests (`FeedServiceTest`) |
| 9 | ✅ 202, same-host override 202, other host 400, identical 404 body for wrong token and paused feed, 429 on the 31st call | Behat trigger scenarios |
| 10 | ✅ 401 without signature, 202 with signature, override name written | Behat "signed triggers" |
| 11 | ✅ Unshare pauses; owner resume takes over as creator | Behat |
| 12 | ✅ Paused at the next run after `group:removeuser` | Behat |
| 13 | ✅ `user:disable` pauses; deleting the folder owner deletes the feeds in their folders (audit "deleted by system (folder owner deleted)") | Behat and scripted check |
| 14 | ✅ `budget_reached`, no file | Behat "downloads stop at the daily transfer limit"; once-per-day notification in unit tests |
| 15 | ✅ OCS 403, trigger 404; feeds off keeps one-off links | Behat; menu entry only in Vitest |
| 16 | ✅ Audit entries for create, run (`started by create:<uid>`, URL without query), "sign-in changed" without values, pause, resume, delete; no secret in `audit.log` or `nextcloud.log` | Scripted check with `admin_audit`; Activity app is not part of this repository and was not checked |
| 17 | ✅ Deleting the file deletes the feed; renamed folder keeps running | Behat |
| 18 | ✅ External storage → 403 | Behat (`@local_storage`); Team folders only in unit tests (app not in this repository) |
| 19 | ✅ Anonymous OCS call → 401 | Behat |

Two bugs found during the run were fixed with regression tests: a feed file with a numbered name was renamed on every changed run (`FeedRunService`), and deleting a feed creator after the folder owner logged `NoUserException` errors and left the owner's feeds behind (`FeedMemberResolver`, `FeedLifecycleService::deleteAllInFoldersOf`).
