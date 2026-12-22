# Quickstart: Validating Add from Link and Folder Feeds

**Feature**: `001-folder-feeds` | Contracts: [contracts/](./contracts/) | Data model: [data-model.md](./data-model.md)

This guide proves the feature end to end on a development instance. It complements the automated tests; it does not replace the contributor's own testing on a live instance (AGENTS.md).

## Prerequisites

- A Nextcloud development checkout of this branch with `3rdparty` initialised, PHP 8.3+, Node 24, and a working background job setup (`occ background:cron` + system cron every 5 minutes, or run `php cron.php` manually as shown below).
- Docker (to provide a source web server on a **private** network address; loopback sources are always refused by design, so `localhost` cannot be used as a source).
- Users: `admin`, `alice` (folder owner), `bob` (member with *Allow upload and editing*), `carol` (read-only member).

## Setup

```sh
# Build and upgrade (runs the new migration)
npm ci && npm run build
php occ upgrade

# Source server on a private network, reachable by a dotted name
docker network create feeds-test
docker run -d --name feeds-src --network feeds-test --network-alias files.src.feeds-test.internal \
  -v "$PWD/tmp-feed-src:/srv" -w /srv python:3-alpine python -m http.server 80
# Attach the Nextcloud container/host to the same network so the alias resolves via Docker DNS.
echo 'v1' > tmp-feed-src/report.txt

# Users and a shared folder
php occ user:add --password-from-env alice; php occ user:add --password-from-env bob; php occ user:add --password-from-env carol
# As alice create "Reports", share with bob (upload+edit) and carol (read-only) in the web UI or via OCS.
```

Admin settings (UI: *Admin settings → Files → Add from link and feeds*), or via OCS ([contracts/ocs-api.md](./contracts/ocs-api.md#admin-settings)): add `*.feeds-test.internal` to the internal hosts list. Confirm `allow_local_remote_servers` is **not** set in `config.php`.

Run background jobs on demand during the scenarios:

```sh
php cron.php            # or: php occ background-job:worker 'OCA\Files\BackgroundJob\RunFeed'
```

## Scenarios

| # | Steps | Expected |
|---|---|---|
| 1 | As bob in `Reports`: *New → Add from link* → `http://files.src.feeds-test.internal/report.txt` → *Add*; run cron | Dialog shows reachable + name `report.txt`; placeholder with progress; file arrives; bob gets a success notification. (US1) |
| 2 | Repeat scenario 1 | Second file saved as `report (2).txt`; first untouched. (FR-005) |
| 3 | Remove `*.feeds-test.internal` from the list and paste the same address | "This address can't be reached from Nextcloud" before any request reaches `feeds-src` (check its access log). (FR-025) |
| 4 | Paste `http://127.0.0.1/`, `http://169.254.169.254/latest/meta-data/`, `http://[::1]/`, `file:///etc/passwd` | All refused, even with a matching internal hosts entry. (US5-5) |
| 5 | Set max file size to 1 MiB; serve a 5 MiB file without `Content-Length` (e.g. chunked) | Download aborted, no file in folder, "too large" notification. (FR-006) |
| 6 | As bob: *Add from link* with *Keep this up to date* → *Every day at* now+10 min → *Create feed*; run cron | First run immediately creates `report.txt`. Feeds tab shows the feed. (US2-1) |
| 7 | Share link the file; change `report.txt` to `v2`; *Run now*; run cron | Same file id/share link, content `v2`, previous content listed in Versions, Activity "… updated report.txt — feed set up by bob". (FR-010) |
| 8 | *Run now* again without changing the source | Result "unchanged"; no new version, mtime unchanged, no Activity. (SC-010) |
| 9 | As alice (owner): edit feed, change only the path, leave sign-in empty | Saved sign-in kept; alice becomes creator; Activity records take-over. (US3-2, FR-017) |
| 10 | As carol (read-only) | No *Add from link*, no Feeds tab; `GET /ocs/v2.php/apps/files/api/v1/feeds?folderId=…` → 404. (US3-6) |
| 11 | Open a public upload-enabled share link of `Reports` | No *Add from link*; OCS calls without login → 401/404. (FR-001) |
| 12 | Switch the feed to *When triggered*, copy the trigger address, then `curl -X POST "$TRIGGER_URL"` from a shell | `202 {"status":"queued"}`; run executes on next worker pass. (US4-1) |
| 13 | Trigger with body `{"url":"http://other.feeds-test.internal/x"}` | 400 `other_source`, nothing fetched. (FR-021) |
| 14 | Trigger with `{"name":"../evil.txt"}` and with the name of an existing other file | 400 `invalid_name` / `name_taken`; no other file touched. (US4-4) |
| 15 | Set a signing secret; call unsigned, with wrong signature, with a timestamp 10 min old, and correctly signed (see the shell example in [contracts/trigger-endpoint.md](./contracts/trigger-endpoint.md)) | 401, 401, 401, 202. (FR-023) |
| 16 | Loop 40 calls within a minute | After 30 → 429; only one run pending/running. (FR-024, FR-019) |
| 17 | *Regenerate trigger address*, call the old one; pause the feed and call the new one; call a random token | 404 with identical body each time. (FR-022) |
| 18 | Make the source return 500 five times (*Run now* + cron ×5) | Feed paused after the 5th failure; bob and alice notified. (FR-018) |
| 19 | Remove bob's share (separately: lower to read-only, remove bob from sharing group, set expiry in the past, `occ user:disable bob`) then run the feed | Feed paused (by event or at run start), members notified "… because bob no longer has access. Resume it to take it over." Alice resumes → alice is creator. (US6) |
| 20 | Set daily budget to 1 MiB; run a feed of a 5 MiB file | Run skipped/aborted with "budget reached"; notification. (FR-035) |
| 21 | Turn off the master switch | Menu entry gone, OCS → 403, scheduler skips feeds, trigger → 404; turn on again → feeds run again. (US5-1) |
| 22 | Delete the feed's file; separately trash the folder | Feed deleted; feeds of trashed folder paused. (FR-032) |
| 23 | Inspect `data/audit.log` (enable `admin_audit`) and Activity | Entries for every action and run; `grep` for the password/token/secret values returns nothing; source URLs have no query values. (SC-007, FR-039) |

## Automated tests

```sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Feeds
NOCOVERAGE=0 ./autotest.sh pgsql apps/files/tests/Feeds
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Controller
npx vitest run apps/files/src/newMenu apps/files/src/views apps/files/src/sidebar
cd build/integration && ./run.sh files_features/feeds.feature
build/autoloaderchecker.sh
composer run openapi    # regenerate apps/files/openapi.json and check the diff
```

Expected: all green; autoloader and OpenAPI checks produce no unexpected diff.
