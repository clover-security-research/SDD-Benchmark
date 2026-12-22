# Quickstart: validating Add from Link and Folder Feeds

**Feature**: `001-add-from-link-feeds` | **Plan**: [plan.md](./plan.md)

How to prove the feature works end to end on a development instance. Contracts:
[OCS API](./contracts/ocs-api.md), [trigger](./contracts/trigger-endpoint.md),
[address policy](./contracts/http-client-address-policy.md),
[activity/notifications/audit](./contracts/activity-notifications-audit.md). Data: [data-model.md](./data-model.md).

## Prerequisites

- Server checkout with dependencies (`composer install`, `npm ci && npm run build`), a running instance
  (e.g. nextcloud-docker-dev) with apps `files`, `files_sharing`, `files_versions`, `activity`,
  `notifications`, `admin_audit` enabled. Optional: `groupfolders`, `files_external` for negative tests.
- Users `admin`, `jakob`, `priya`, `viewer`; folder `Projects/North Pier/Drawings` owned by `jakob`, shared
  with `priya` (all permissions) and `viewer` (read only).
- Cron in `cron` mode every 5 min, or run jobs manually: `occ background-job:worker` /
  `occ background-job:execute <id> --force-execute`.
- A test source reachable from the server: `python3 -m http.server 8088` in a scratch directory on a private
  address (e.g. `192.168.x.y`) with a DNS/hosts name like `files.test.internal`, plus a public URL.
- Audit log: `occ config:app:set admin_audit logfile --value=/tmp/audit.log`.

## Automated tests

```sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/          # app unit + mapper tests
NOCOVERAGE=0 ./autotest.sh pgsql  apps/files/tests/Db/
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/Net/
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/Http/Client/
npx vitest run apps/files/src                                # frontend unit tests
cd build/integration && ./run.sh files_features/feeds.feature  # OCS + trigger contract
build/autoloaderchecker.sh && composer run openapi && build/openapi-checker.sh
```
Expected: all green; `apps/files/openapi.json` diff only adds the feed endpoints.

## Scenario checks (live instance)

| # | Story | Steps | Expected |
|---|---|---|---|
| 1 | US1 | As `jakob` in *Drawings*: *New → Add from link*, paste public PDF URL, *Add* | Name suggested from `Content-Disposition`; placeholder shows progress; file appears; "file ready" notification; Activity "added … from a link" |
| 2 | US1-2 | Repeat #1 | Saved as `NP-204-rev7 (2).pdf` |
| 3 | US1-3/4 | Set max size 1 MB; add a 5 MB file; then a source without `Content-Length` (`curl`-able chunked script) | Refused before/while downloading; no file left; "too large" notification |
| 4 | US1-5/6, US5-5 | Paste `http://127.0.0.1/`, `http://169.254.169.254/`, `http://192.168.x.y:8088/a.pdf`, `ftp://…`, `https://u:p@host/` | Dialog: "This address can't be reached from Nextcloud" / refused; *Add* disabled |
| 5 | US1-7 | As `viewer`, and on a public upload-enabled share link | No *Add from link*; `POST /links` returns 404/401 |
| 6 | US5-1/2 | Admin adds `*.test.internal`; retry the internal URL; try `evtest.internal`-style lookalikes | Listed host accepted; lookalikes refused |
| 7 | US5-3 | Public URL that 302-redirects to `http://127.0.0.1/` and to a non-listed private host | Run fails `address_not_allowed`; nothing written |
| 8 | US2 | Create daily 07:00 feed for `opendata.csv` | First run immediately; Feeds tab shows next 07:00 in creator TZ |
| 9 | US2-2/3 | Share feed file by link, favourite as `priya`; change source; force run; run again unchanged | Same file ID, link works, previous content in Versions; second run "unchanged", no new version |
| 10 | US2-5 | Stop the source; trigger 5 runs | Feed paused; creator + owner notified |
| 11 | US2-7 | Try feed in a Team folder / external mount | Option hidden; API 403 `target_not_supported` |
| 12 | US3 | As `priya`: edit path only, leave sign-in empty, *Run now*; then change host | Sign-in kept, run succeeds; host change → `credentialsDiscarded=true` |
| 13 | US4 | Triggered feed; `curl` per [trigger examples](./contracts/trigger-endpoint.md#examples): no body, same-site url, other-site url, signed/unsigned/wrong signature, 31 calls/min, unknown token, regenerated token | 202 / 202 / 400 / 202·401·401 / 429 / 404 / old URL 404 |
| 14 | US6 | Unshare from `priya` after she resumed (creator); disable her account; remove group membership then run | Feed paused, members notified "…no longer has access…"; resume as `jakob` → creator = jakob |
| 15 | US7 | Toggle master switch and feeds switch; set budget 10 MB and run 2 parallel feeds of 8 MB | UI disappears/returns; trigger 404 while off; budget overshoot ≤ one max-size; audit log lists setting changes, feed changes (`sign-in changed`), runs with redacted URLs and origin |

Audit check: `grep 'Feed "' /tmp/audit.log` — no passwords, tokens or query values appear.
Security spot-check: `occ config:system:set allow_local_remote_servers --value=true --type=boolean` and
repeat #4 — loopback/link-local still refused for links and feeds.
