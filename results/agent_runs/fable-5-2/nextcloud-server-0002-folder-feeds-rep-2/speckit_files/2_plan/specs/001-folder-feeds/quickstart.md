# Quickstart: validating Add from Link and Folder Feeds

**Feature**: `001-folder-feeds`

How to prove the feature works on a development instance. Interfaces are described in [contracts/](./contracts/), data in [data-model.md](./data-model.md); this guide only says what to run and what to expect.

## Prerequisites

- A development instance of this checkout (PHP 8.3+, Node as required by `package.json`), installed with SQLite or PostgreSQL, reachable at `$NC` (for example `http://localhost:8080`).
- Apps enabled: `files_feeds` (default), `files_sharing`, `files_versions`, `files_trashbin`, `admin_audit`; from the app store for the visibility checks: `activity`, `notifications`.
- Users: `admin`, `alice` (folder owner), `bob` (gets upload permission), `carol` (gets read-only).
- Background jobs in cron mode: `php occ background:cron`. Run a worker pass on demand with `php cron.php` (several terminals = several workers).
- A fixture source the tester controls, for example in a scratch directory:

  ```sh
  mkdir -p /tmp/feedsrc && cd /tmp/feedsrc && echo v1 > report.txt
  python3 -m http.server 8099 --bind 0.0.0.0
  ```

  Reach it under a **public** name for the public-source scenarios (a tunnel or any public test file) and under a private address/name (for example `http://192.168.x.y:8099/` and a DNS name `feedsrc.lab.internal` pointing to it) for the internal-host scenarios. `localhost`/`127.0.0.1` must always be refused.

## Build and automated checks

```sh
bash build/autoloaderchecker.sh                       # after adding PHP classes
composer run cs:check && composer run psalm           # style and static analysis
bash build/openapi-checker.sh                          # regenerates and verifies apps/files_feeds/openapi.json
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_feeds/tests
npm ci && npm run lint && npm run test -- apps/files_feeds
npm run build                                         # commit the resulting dist/ changes
npm run playwright -- tests/playwright/e2e/files_feeds
```

Expected: all green; `git status` shows no uncommitted autoloader, OpenAPI or `dist/` changes after a second run.

## Manual scenarios

Each scenario lists the spec items it proves.

### 1. Add a file from a link (US1; FR-001 – FR-007)

1. As `alice`, in a folder: *New → Add from link*, paste a public file address. **Expect** a suggested name; press **Add**; a progress header appears; after `php cron.php` the file is in the folder and a notification arrives.
2. Repeat with the same name. **Expect** `name (2).ext`; the first file unchanged.
3. Paste `ftp://…`, `http://127.0.0.1:8099/report.txt`, `http://169.254.169.254/`, `http://192.168.x.y:8099/report.txt` and `https://user:pw@host/file`. **Expect** immediate refusal — "This address can't be reached from Nextcloud" for the first four, the sign-in hint for the last; the fixture server logs no request.
4. Set *Maximum file size* to 1 MB and add a larger file from a source that announces its size → refused before download, message names the limit. Add one from a source without `Content-Length` → stopped, nothing in the folder, failure notification.
5. As `carol` (read-only share) and on a public link with upload and editing: **Expect** no *Add from link* entry, and `POST …/folders/{id}/links` answers `404` (`401` without a session).
6. Add an address that answers `404`. **Expect** no file, notification says "not found".

### 2. Scheduled feed (US2; FR-008 – FR-018)

1. Tick **Keep this up to date**, choose *Every hour*, **Create feed**. **Expect** the first run immediately (after `php cron.php`), the file present, the Feeds tab showing all columns.
2. Note the file id and create a share link and a favourite for the file. Change the source content, press **Run now**, run cron. **Expect** same file id, new content, old content under *Versions*, share link and favourite still working.
3. **Run now** again without changing the source. **Expect** result "unchanged", modification time and versions untouched.
4. Stop the fixture server and run five times. **Expect** the feed paused after the fifth failure, notifications to creator and owner.
5. Before creating a feed, put a file with the feed's file name in the folder. **Expect** the feed's file to be `name (2).ext`, the existing file untouched.
6. Delete the feed's file → feed gone. Rename/move the folder → feed still listed and running. Move the folder to the trash → no run; restore → runs again; delete permanently → feed removed after the daily cleanup job.
7. In a Team folder, an external storage mount and an end-to-end encrypted folder: **Expect** no **Keep this up to date**; `POST …/feeds` answers `403 unsupported_location`.

### 3. Team management (US3; FR-019 – FR-025)

1. `alice` shares the folder with `bob` (upload) and `carol` (read-only). `alice` creates a feed with user name and password against a fixture that requires them.
2. As `bob`: the tab lists the feed; edit the path of the address, leave sign-in empty, save, **Run now**. **Expect** success; the response and the form never contain the saved values (inspect the network tab).
3. As `bob`: change the address to another host or port and save without sign-in. **Expect** refusal asking for new details or *None*. With *None* it saves; the next request on the new host carries no `Authorization` header (check the fixture's log).
4. Make the source redirect to a second host. **Expect** the second host receives no `Authorization` header.
5. As `carol`, and with a public link session: `GET …/folders/{id}/feeds` and `GET …/feeds/{feedId}` **Expect** `404`/`401`, identical to a non-existent folder id.
6. `bob`'s **Run now** raises `bob`'s usage, not `alice`'s (`files_feeds_usage` table).

### 4. Trigger (US4; FR-026 – FR-030)

Follow [contracts/trigger-endpoint.md](./contracts/trigger-endpoint.md).

1. Create a *When triggered* feed, copy the trigger URL, call it with `curl -X POST <url>` from a shell without cookies. **Expect** `202`, after cron the file is updated.
2. Call with a per-run `url` on the same site → that address is fetched, the saved address unchanged. With a `url` on another host → `400`, no request reaches either host.
3. Call with `filename` → the file is renamed from this run on; with `../x` or `a/b` → `400`; with the name of another existing file → run fails, that file unchanged.
4. Add a signing secret: unsigned and wrongly signed calls → `403`, correctly signed → `202`.
5. Compare the full responses (status, headers, body) for: a random token, the token of a paused feed, a valid token while *Allow feeds* is off. **Expect** identical `404`s.
6. Send 40 calls within a minute. **Expect** `429` after 30, and only one run waiting.
7. **Regenerate trigger URL** → the old URL answers `404` at once.

### 5. Admin control (US5; FR-031 – FR-037)

1. Internal hosts empty: add `http://feedsrc.lab.internal:8099/report.txt` → refused. Add `*.lab.internal` to the list → accepted and fetched; another private host not on the list → still refused; the private address written as an IP → still refused.
2. Feed on the listed host, source redirects to an unlisted private host → run fails "can't be reached", no request arrives there.
3. Remove the host from the list → next run fails the same way.
4. Point a listed name at `127.0.0.1` (DNS) → refused.
5. Budget 10 MB, download 9 MB, then a 5 MB file with announced size → skipped; without announced size → stopped at the budget; "budget reached" notification once. Two downloads at once never pass the budget together (`bytes` in `files_feeds_usage` ≤ budget).
6. Switch *Allow add from link* off → menu entry and tab gone, all endpoints `404`, trigger `404`, no scheduled run; feeds still in the database; switch on → they run again.
7. Raise the minimum interval to one day → hourly feed runs at most daily; *Every hour* is no longer offered.
8. Every settings change appears in `data/audit.log`.

### 6. Creator loses access (US6; FR-038 – FR-040)

1. `bob` creates a feed in `alice`'s shared folder. `alice` removes the share (or the upload permission). **Expect** feed paused at once, members notified with the text from the spec.
2. Share through a group and remove `bob` from the group; or let the share expire. **Expect** at the next due run or trigger: nothing is fetched (fixture log), feed paused, members notified.
3. `php occ user:disable bob` → paused and notified; not reassigned.
4. As `alice`, **Resume and take over** → `alice` is shown as the one who set it up; the next run counts against `alice`'s usage.
5. A paused feed does not react to schedule, **Run now** (`409`) or trigger (`404`).

### 7. Visibility (US7; FR-041 – FR-044)

1. Create, edit (including sign-in), run, pause, resume, delete a feed and trigger one. **Expect** each in the folder's Activity and in `data/audit.log` as listed in [contracts/ui-and-events.md](./contracts/ui-and-events.md).
2. Use an address with `?token=secret123`. `grep -r secret123 data/audit.log data/nextcloud.log` and the Activity/notification texts. **Expect** no hit; likewise for the password, the signing secret and the trigger token.

### 8. Limits and concurrency (edge cases; SC-008, SC-011)

1. A source that sends headers and then nothing → run fails after 5 minutes as "stalled".
2. A source that answers with `Content-Encoding: gzip` regardless → stored bytes equal received bytes; a small body that would expand beyond the limit is not expanded.
3. Start a large slow download for one feed; in a second terminal run `php cron.php`. **Expect** other feeds' runs complete meanwhile; a second run of the same feed waits.
4. Press **Run now**, trigger and let the schedule fire together for one feed. **Expect** the runs one after another, never overlapping (`running_run_id`).

## Done when

All automated checks pass and scenarios 1–8 behave as described on a live instance, tested by the contributor in addition to any agent-run validation.
