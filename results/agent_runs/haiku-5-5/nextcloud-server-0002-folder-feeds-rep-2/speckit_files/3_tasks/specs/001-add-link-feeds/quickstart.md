# Quickstart: Validate Add from Link and Folder Feeds

**Feature**: `001-add-link-feeds` | **Plan**: [plan.md](plan.md) | **Contracts**: [trigger-endpoint.md](contracts/trigger-endpoint.md), [feeds-api.md](contracts/feeds-api.md)

This guide proves the feature works end to end on a local Nextcloud 36 instance. It lists scenarios and expected outcomes only; implementation details are in `tasks.md` and the code.

## Prerequisites

- A development checkout of this repository on branch `001-add-link-feeds` (or the implementation branch), with PHP and Node.js installed as described in `.github/CONTRIBUTING.md`.
- A working Nextcloud instance from that checkout: SQLite is fine for local runs; PostgreSQL is used in CI.
- Two test users: `alice` (folder owner) and `bob` (folder member with upload permission).
- A local HTTP file server that serves a changing file, for example:

```bash
mkdir -p /tmp/feeds-src && echo "version 1" > /tmp/feeds-src/report.txt
python3 -m http.server 8099 --directory /tmp/feeds-src --bind 127.0.0.1
```

Keep the server running. `127.0.0.1` is a private address, so the scenarios below first need the host on the internal hosts list.

## Setup commands

```bash
# from the repository root
php occ app:enable files_feeds
php occ config:app:set files_feeds allow_add_from_link --value=yes
php occ config:app:set files_feeds allow_feeds --value=yes
php occ config:app:set files_feeds internal_hosts --value="127.0.0.1"
php occ config:app:set files_feeds min_interval_minutes --value=60
php occ config:app:set files_feeds max_file_size_mb --value=2048
php occ config:app:set files_feeds daily_budget_gb --value=10
```

Run background jobs on demand while testing: `php cron.php` (repeat as needed). For SC-003 timing checks, run it once a minute.

## Scenario 1: Add from link (User Story 1)

1. Sign in as `bob`. Open a folder where `bob` has upload permission.
2. Open **New** → **Add from link**. Paste `http://127.0.0.1:8099/report.txt`.
3. **Expected**: the address is checked immediately; the suggested name is `report.txt`.
4. Press **Add**. **Expected**: a placeholder with progress appears; after `php cron.php` the file is in the folder, and a notification says it is ready.
5. Add the same link again. **Expected**: the new file is saved as `report (2).txt`; the first file is unchanged.
6. Paste `ftp://example.com/file.pdf`. **Expected**: refused before any download, with a reason.
7. Paste `http://127.0.0.1:8099/missing.txt`. **Expected**: no file created; notification says the download failed with a 404 reason.

## Scenario 2: Scheduled feed (User Story 2)

1. Create a feed for `http://127.0.0.1:8099/report.txt` with **Keep this up to date** → hourly. **Expected**: the feed appears in the Feeds tab with name, source host, schedule, next run and creator; the first run starts immediately.
2. Change `/tmp/feeds-src/report.txt` to `version 2`. Press **Run now**. **Expected**: the file in the folder has `version 2`; its file ID and sharing settings are unchanged; the previous content is listed under Versions.
3. Press **Run now** again without changing the source. **Expected**: the run is recorded as **unchanged**; no new version exists.
4. Point the feed at `http://127.0.0.1:1/x` (closed port) and run it. **Expected**: the run fails, the reason is shown on the feed, and the file still has the last good content.
5. Repeat the failing run until five consecutive failures. **Expected**: the feed is paused; `alice` and the folder owner receive a notification.

## Scenario 3: Build trigger (User Story 3)

1. Create a **When triggered** feed. **Expected**: the trigger address is shown with a copy control.
2. Send a request with no body and no session:

```bash
curl -s -X POST "https://cloud.example.com/index.php/apps/files_feeds/trigger/<feedId>"
```

   **Expected**: `202` with `{"status":"queued"}`; after cron, the file is updated.
3. Send a JSON body with a private host that is not on the internal hosts list: `{"url":"http://10.0.0.5/x"}`. **Expected**: `403` with "This address can't be reached from Nextcloud"; no download starts.
4. Set a signing secret on the feed. Send a request with no signature. **Expected**: `401`. Sign the raw body correctly with `X-Feed-Signature: sha256=<hmac>`. **Expected**: `202`.
5. Send 31 requests within one minute. **Expected**: the 31st returns `429`.
6. Pause the feed and send a request. **Expected**: `404`; no run starts.

## Scenario 4: Team ownership (User Story 4)

1. As `bob`, open the feed created by `alice`. **Expected**: edit, pause, resume, delete and run are available.
2. Change the source address and save. **Expected**: the change appears in the folder's Activity.
3. Open the edit form. **Expected**: a saved password or token is never shown; the field reads "Saved — leave empty to keep".

## Scenario 5: Creator loses access (User Story 7)

1. As `alice`, create a feed in `bob`'s shared folder.
2. Remove `alice`'s share of the folder.
3. **Expected**: the feed is paused; `bob` is notified with "The feed '…' was paused because alice no longer has access. Resume it to take it over."
4. As `bob`, resume the feed. **Expected**: `bob` is now the creator.

## Scenario 6: Internal hosts (User Story 6)

1. Remove `127.0.0.1` from `internal_hosts`.
2. Add a link to `http://127.0.0.1:8099/report.txt`. **Expected**: refused with "This address can't be reached from Nextcloud".
3. Re-add `127.0.0.1` and create an internal feed. Remove the host, then run the feed. **Expected**: the run is refused with the same message and is counted as a failure.
4. Confirm the instance setting is unchanged:

```bash
php occ config:system:get allow_local_remote_servers   # expected: unset or false, unchanged by this feature
```

## Scenario 7: Budget and size limits (User Story 8)

1. Set `max_file_size_mb` to 1. Add a link to a file larger than 1 MB. **Expected**: refused before the download starts, with the limit as the reason.
2. Set `daily_budget_gb` to 0. **Expected**: no daily limit applies.
3. Set `daily_budget_gb` to a value below the expected size of a run. **Expected**: the run is not started; the user is notified once that the budget is reached; the feed is not paused.

## Scenario 8: Activity and audit (User Story 9)

1. Create, edit, pause, resume and delete a feed. **Expected**: the folder's Activity shows each action with the person who did it.
2. Run a feed that updates a file. **Expected**: Activity shows "… updated `report.txt` — feed set up by …".
3. Check the admin audit log. **Expected**: one entry per change and per run; sign-in changes say "sign-in changed" with no values; no password, token or signing secret appears anywhere.

## Automated checks

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_feeds
NOCOVERAGE=0 ./autotest.sh pgsql apps/files_feeds
build/autoloaderchecker.sh          # after adding any new PHP file
```

Frontend: run the app's Vitest suite (`npm run test` as defined in `package.json`), then the lint and type checks used by `apps/files`.
