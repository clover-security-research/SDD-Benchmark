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
