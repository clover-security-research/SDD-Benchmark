# Quickstart: validating Add from Link and Folder Feeds

How to prove the feature works end to end on a development instance. Interfaces are described in [contracts/](./contracts/), stored data in [data-model.md](./data-model.md).

## Prerequisites

- A running development instance of this checkout (PHP 8.3+, Node 24) with background jobs set to **Cron**.
- Apps enabled: `files_sharing`, `files_versions`, `activity`, `notifications`, `admin_audit`.
- Accounts: `admin`, `jakob`, `priya`, `guest1`. A folder `Project` owned by `priya`, shared with `jakob` with Upload permission and with `guest1` read-only.
- A source you control. Any static web server works, for example from an empty directory:

  ```sh
  mkdir /tmp/feed-src && cd /tmp/feed-src && echo v1 > report.txt && php -S 0.0.0.0:8099
  ```

  For "public address" scenarios use any reachable public file. For "internal host" scenarios give the machine a name that resolves to its private address, e.g. `files.test.internal`.

## Commands

```sh
npm ci && npm run build                                   # build the web interface
php occ upgrade                                           # apply the new migration
php cron.php                                              # run one background-job cycle (repeat to advance)
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Feed   # backend tests of the feature
npm run test -- apps/files/src                            # frontend unit tests
npm run playwright -- tests/playwright/e2e/files          # end-to-end tests
build/autoloaderchecker.sh                                # after adding PHP files
```

## Scenarios

Run `php cron.php` after each step that queues work.

### 1. Add a file from a link (User Story 1)

1. As `jakob` open `Project`, choose *New → Add from link*, paste a public `https` address, press **Add**.
   **Expect**: a placeholder with progress above the file list; after cron the file is in the folder and a success notification arrives.
2. Add the same link again. **Expect**: `name (2).ext`; the first file is unchanged.
3. Paste `ftp://example.com/a`, `https://user:pw@example.com/a`, `http://127.0.0.1/` and `http://files.test.internal:8099/report.txt` (internal hosts list empty).
   **Expect**: each refused in the dialog; the last three with "This address can't be reached from Nextcloud" or the sign-in hint; the source's access log shows no request.
4. As `admin` set *Maximum file size* to 1 MB and add a link to a larger file. **Expect**: refused before download when the size is announced; otherwise stopped, nothing saved, failure notification.
5. As `guest1`, and on a public link of `Project` with upload allowed: **Expect** no *Add from link* entry; `POST /links` answers `404` / requires sign-in.

### 2. Feed keeps a file current (User Story 2)

1. As `admin` add `files.test.internal:8099` to *Internal hosts*.
2. As `jakob` add `http://files.test.internal:8099/report.txt` with *Keep this up to date → Every hour*, **Create feed**.
   **Expect**: first run after cron; file `report.txt` exists; Feeds tab of `Project` lists the feed for `jakob` and `priya` with host, schedule, last and next run, "set up by Jakob".
3. Create a public link share for `report.txt` and mark it favourite. Change the source (`echo v2 > report.txt`), press **Run now**.
   **Expect**: same file id, share link shows `v2`, *Versions* holds `v1`.
4. **Run now** again without changing the source. **Expect**: last run "unchanged", file mtime untouched.
5. Stop the source server and run the feed 5 times. **Expect**: feed paused; `jakob` and `priya` notified.
6. In a Team folder and on external storage (if available): **Expect** no *Keep this up to date*; `POST /feeds` answers `400`.

### 3. Shared management and sign-in (User Story 3)

1. As `jakob` create a feed with user name and password. As `priya` open *Edit*.
   **Expect**: "Saved — leave empty to keep"; no response of the API contains the password.
2. As `priya` change only the path, save, **Run now**. **Expect**: the source still receives the `Authorization` header; `priya` is now "set up by".
3. As `priya` change the host to a second server you control, leaving sign-in empty.
   **Expect**: form says sign-in must be entered again; the second server never receives an `Authorization` header.
4. Let the first server redirect to the second. **Expect**: the redirect is followed (if allowed) without the header.
5. As `guest1` call every feed endpoint with the feed's id. **Expect**: `404`, identical to an unknown id.

### 4. Trigger URL (User Story 4)

Follow the examples in [contracts/trigger-url.md](./contracts/trigger-url.md) against a *When triggered* feed.

**Expect**: `202 {"run":"queued"}` and an updated file after cron; per-run `url` on the same site is fetched once and not saved; a `url` on another host → `422` and no request at either server; wrong secret, paused feed, hourly feed and disabled feature → the same `404`; with a signing secret, unsigned calls → `401`; the 31st call within a minute → `429`; a `name` with `../` → `422`; a `name` of another file in the folder → run fails, that file is untouched; after *Regenerate*, the old URL → `404`.

### 5. Admin control (User Story 5)

1. Remove the internal host again. **Expect**: the feed's next run fails with "can't be reached"; no request at the source.
2. With the host listed, make the source redirect to a private address that is not listed (and to `http://169.254.169.254/`). **Expect**: run fails at the redirect; no request there.
3. Point `files.test.internal` at `127.0.0.1` in the resolver. **Expect**: refused although the name is listed.
4. Set *Daily transfer budget* to 1 MB and fetch 2 MB. **Expect**: stopped or skipped, one "budget reached" notification that day.
5. Switch *Allow add from link* off. **Expect**: menu entry gone, cron fetches nothing, trigger answers `404`; feeds are still listed after switching back on.
6. Set *Minimum feed interval* to one day. **Expect**: the hourly feed runs at most daily; the dialog no longer offers *Every hour*.
7. Confirm the system setting `allow_local_remote_servers` is unset throughout, and that setting it to `true` does not make unlisted private hosts reachable through this feature.

### 6. Feed stops when its person goes (User Story 6)

For a feed set up by `jakob`, in turn: unshare `Project`, change the share to read-only, remove `jakob` from the group a group share goes through, disable `jakob`, delete `jakob`.
**Expect** each time: no further write; feed paused with "…because Jakob no longer has access. Resume it to take it over."; after `priya` resumes, she is "set up by" and runs count against her budget.
Also: delete the feed's file → feed gone, Activity records it; rename/move `Project` → next run updates the file in the new place.

### 7. Traceability (User Story 7)

After the scenarios above, check Activity as `priya` and `data/audit.log` as `admin` against FR-046 and FR-047, then search Activity, notifications, `nextcloud.log` and `audit.log` for the test password, the signing secret, the trigger secret and any query string used in a source address. **Expect**: every action and run present; no hit for any secret or query string.
