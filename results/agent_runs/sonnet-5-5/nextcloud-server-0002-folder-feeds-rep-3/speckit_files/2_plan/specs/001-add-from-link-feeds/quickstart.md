# Quickstart: Validating Add from Link and Folder Feeds

Reference: [contracts/](contracts/), [data-model.md](data-model.md).

## Prerequisites
- Dev instance from this checkout (`occ maintenance:install`, sqlite is fine), background jobs via cron (`php cron.php` loop) or `occ background-job:worker`.
- Two users: `alice` (owner), `bob` (share recipient with Upload+Update on `/Reports`), a third `carol` with no access.
- A test source: `python3 -m http.server` in a directory with `report.pdf` (public/loopback → loopback is *internal*, so first test the refusal).
- Run `build/autoloaderchecker.sh` after adding PHP files; `npm ci && npm run build` for the frontend.

## Automated checks
```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Feed
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Db apps/files/tests/Controller apps/files/tests/BackgroundJob apps/files/tests/Listener
npm run test -- apps/files/src
cd build/integration && ./run.sh features/files-feeds.feature
```

## Manual scenarios (live instance)
1. **Add from link (US1)**: as alice, *New → Add from link*, paste the URL → file appears, notification "ready". Repeat with an existing name → `report (2).pdf`; with `ftp://…` → rejected; with `occ config:app:set files feeds_max_file_size --value=1048576` and a larger file → refused before download.
2. **Internal address rules (US5)**: source on `127.0.0.1` → "This address can't be reached from Nextcloud". Add `localhost`/the host to internal hosts → accepted and works; remove it → next run fails with a clear reason. Confirm `allow_local_remote_servers` is unchanged.
3. **Redirects/SSRF**: source that 302s to `http://127.0.0.1/…` → run fails; credentials set for host A are not sent to a redirect target on host B (check source server logs).
4. **Feed + versions (US2)**: create an hourly feed, change the source file, press *Run now* → same file id/share link, previous content under *Versions*; unchanged source → no new version, result "unchanged".
5. **Team management (US3)**: create a feed with Basic auth as alice; as bob edit URL path (same host), save, run → success, API/DOM never contains the password; change host → credentials cleared. As carol `GET …/feeds?folderId=` → 404.
6. **Trigger (US4)**: `curl -X POST "<triggerUrl>"` → `202 {"run":"queued"}`; with `-d '{"url":"…","name":"x.pdf"}'`; wrong token → 404; with signing secret: wrong/missing signature → 401; 31 calls in a minute → 429; paused feed → 404.
7. **Lifecycle (US6)**: remove bob's share / disable bob / delete bob (feeds he created in alice's folder) → pause+notification, pause+notification, handover to alice respectively.
8. **Activity & audit (US7)**: check the folder Activity stream and `data/audit.log` (with `admin_audit` enabled): entries exist, changed fields only, no passwords, no URL query secrets.
9. **Budget**: `occ config:app:set files feeds_daily_budget --value=1048576`; start several runs at once → none exceeds the budget, budget notification appears.

## Pass criteria
All automated suites green; each manual scenario yields the stated outcome; grepping responses, `nextcloud.log`, audit log and notifications for the test password/secret finds nothing (SC-009).
