# Quickstart: Validate Add from Link and Folder Feeds

**Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md) | **Contracts**: [feeds-api.md](./contracts/feeds-api.md), [trigger-api.md](./contracts/trigger-api.md)

This guide shows how to run the feature on a live Nextcloud 36 instance and check each user story. It does not contain implementation code. The steps are for the contributor, who must also test on their own instance before submitting (AGENTS.md, Tests).

## Prerequisites

- A Nextcloud server checkout from this repository, on the feature branch, with `files_feeds` present under `apps/`.
- A database (SQLite is enough for a first run; run the PostgreSQL pass before merge).
- PHP 8.3, Node.js and npm as used by the repository.
- Two local test users, `alice` and `bob`, and a shared folder `Reports` owned by `alice`, shared with `bob` with Upload permission.
- An HTTP server that you control for sources, reachable from the instance. For internal-host tests, one server on a private address (for example a LAN host or `localhost` with `allow_local_remote_servers` **off**).
- `curl`, `openssl`.

## 1. Build and install

```sh
cd <repo root>
npm ci
npm run build
php occ app:enable files_feeds
php occ upgrade
```

Expected: the migration creates the three `oc_files_feeds_*` tables. `php occ app:list` lists `files_feeds` as enabled (FR-065).

## 2. Unit and integration tests

```sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_feeds
npm test -- apps/files_feeds
php build/autoloaderchecker.sh
```

Expected: all PHPUnit and Vitest tests pass. `autoloaderchecker` reports no missing classes.

## 3. Admin settings (User Story 6)

1. Log in as an administrator. Open the admin settings, section for Feeds (name chosen by the app).
2. Set the maximum file size to 60 GB. Save.
   - Expected: refused with the allowed range (1 MB to 50 GB), nothing saved.
3. Set the minimum interval to 30 minutes. Save.
   - Expected: refused with the allowed range (1 hour to 1 week).
4. Set the internal hosts list to `intranet.example.com` and `.lan`, one per line. Save.
5. Open the admin audit log.
   - Expected: one entry per changed setting, with the old and new values (FR-058).
6. Turn off "Allow feeds". Open the Files New menu as `alice`.
   - Expected: "Add from link" is offered; "Keep this up to date" is not (FR-053).
7. Turn off "Add from link" as well.
   - Expected: the New menu entry is gone everywhere (User Story 6 scenario 1).

Turn both back on before continuing.

## 4. Add from link (User Story 1)

1. As `alice`, open `Reports`. Choose New → Add from link.
2. Paste `https://<your-server>/files/report.csv` (a public https file you control).
   - Expected: the dialog shows the suggested name `report.csv` immediately (FR-004).
3. Paste `ftp://example.com/x.csv`.
   - Expected: refused before any download, with a message (User Story 1 scenario 4).
4. Add the valid link. Expected: the dialog closes; a notification arrives when the file is ready (FR-008).
5. Add the same link again.
   - Expected: the new file is `report (2).csv`; the first file is unchanged (FR-005).
6. Serve a file with a `Content-Length` above the maximum file size (set a small maximum, e.g. 1 MB, for this test).
   - Expected: refused before any data is transferred, with the reason (User Story 1 scenario 5).
7. Serve a response that stops after half the body.
   - Expected: no partial file in the folder; a failure notification with the reason (FR-007).
8. As `bob` (Upload permission) and as a member with read-only permission:
   - Expected: `bob` can add; the read-only member does not see New → Add from link (FR-026).

## 5. Feed updates (User Story 2)

1. As `alice`, open `Reports` → Add from link → "Keep this up to date".
2. Choose "Every hour" and save.
   - Expected: the first run starts at once and `report.csv`-style file appears (User Story 2 scenario 1).
3. Note the file's version list. Change the content at the source. Trigger a run with Run now (Feeds tab).
   - Expected: the same file path has the new content; the previous content is listed under its versions (FR-013); an existing share link to the file shows the new content (SC-003).
4. Run again without changing the source.
   - Expected: the run is recorded as "unchanged"; no new version is created (FR-014).
5. Rename the folder. Run again.
   - Expected: the feed still updates the same file (FR-017).
6. Delete the feed's file in the folder.
   - Expected: the feed is deleted; no new file is created (FR-016).

## 6. Team management (User Story 3)

1. As `alice`, create a feed with basic sign-in (username and password) on a test server that requires it.
2. As `bob`, open the Feeds tab of `Reports`.
   - Expected: the feed is listed with name, host, schedule, last run, next run and creator (FR-063, User Story 3 scenario 1).
3. As `bob`, edit the feed, change only the address, leave the sign-in fields empty, save.
   - Expected: the feed still authenticates (FR-022). The sign-in fields show that credentials are saved.
4. As `bob`, open the edit form again.
   - Expected: the saved password is never shown (FR-021).
5. Make the feed fail five times in a row (point it to a 500 response).
   - Expected: paused after the fifth failure; `alice` and the folder owner are notified (FR-024).
6. As `bob`, press Resume.
   - Expected: scheduled runs continue; `bob` is now the creator (FR-048).

## 7. Triggers (User Story 4)

1. As `alice`, create a feed with schedule "when triggered" and no signing secret. Copy the trigger address from the Feeds tab (FR-025).
2. Send a trigger without a body, no login, no session:

```sh
curl --silent --write-out '\n%{http_code}\n' --request POST "<trigger address>"
```

   - Expected: `202` and `{"status":"queued"}`; the feed runs and the file is updated (trigger-api.md).
3. Send a trigger with a body containing another `url` and a `fileName`. Expected: this run fetches the other address and writes the file under the given name. The saved address and name are unchanged (User Story 4 scenarios 2 and 3).
4. Send a trigger with `url` pointing to an internal host not on the list.
   - Expected: `400` with the reason; no run starts (User Story 4 scenario 7).
5. Send 31 triggers within one minute.
   - Expected: the 31st returns `429` with `Retry-After`; no extra run is queued (FR-032).
6. Set a signing secret on the feed. Send a trigger without the signature header, then with it (see the signed example in trigger-api.md).
   - Expected: `401` without the signature, `202` with it (FR-030, FR-031).
7. Pause the feed and send a trigger. Expected: `404` (FR-031).

## 8. Address rules (FR-034 to FR-040)

1. Enter `http://localhost/…` or a LAN address in the Add from link dialog.
   - Expected: refused with "This address can't be reached from Nextcloud" (FR-037).
2. Add the same host to the internal hosts list. Repeat.
   - Expected: accepted (FR-036). `allow_local_remote_servers` stays off.
3. Create a feed on an internal host, then remove the host from the list.
   - Expected: the feed is paused with a reason; its members are notified (spec Edge Cases).
4. Point a source at a public URL that redirects to an internal host.
   - Expected: refused at the redirect hop (FR-039). Sign-in details are not sent to the redirect target (spec Assumptions).
5. Send a source that delays the response headers by more than 30 seconds.
   - Expected: the connection attempt times out at 30 seconds (FR-040). A slow body with headers in time is not time-limited.

## 9. Budget (User Story 6, scenario 4)

1. Set the daily budget to 1 MB. Create a feed whose source is 2 MB.
2. Wait for or trigger a run.
   - Expected: the run is skipped and recorded as "skipped for budget"; `alice` is notified; no bytes are counted for the run (FR-043).
3. Set the budget back to 10 GB.

## 10. Lifecycle (User Story 5)

1. As `alice`, create a feed in `Reports`. As `bob`, remove `alice`'s share of `Reports`.
   - Expected: within the next sweep (at most 10 minutes), the feed is paused and `bob` is notified with the feed name and `alice`'s name (SC-007, FR-047).
2. As `bob`, resume the feed.
   - Expected: `bob` becomes the creator (FR-048).
3. Disable `alice`'s account (in the admin user list).
   - Expected: `alice`'s feeds are paused and the folder members are notified (FR-047).
4. Delete a user whose feed is in `Reports`.
   - Expected: the feed is handed to the folder owner, keeps its schedule and is not paused (FR-049).

## 11. Locking and versions (FR-050, FR-051)

1. Lock the feed's file as `bob` in the Files app (file locking).
2. Make the source change and run the feed.
   - Expected: the run is recorded as failed with "file is locked"; the locked file is not overwritten (FR-051).

## 12. Public share and group folder checks

1. Create a public link to `Reports` with "allow upload and editing". Open it in a private window.
   - Expected: no New → Add from link and no Feeds tab (FR-026).
2. Open a group folder (Team folder) as a member.
   - Expected: New → Add from link is offered; "Keep this up to date" is not (FR-064).

## 13. Activity

As `alice`, open the Activity of `Reports`.
- Expected: entries for link added, feed created, edited, paused, resumed, deleted, and each file updated by a feed with the feed name and its creator (FR-060).

## Done when

- All checks above behave as expected on SQLite; the PostgreSQL pass is done before merge.
- Unit tests and autoloader check pass (section 2).
- Every expected result in sections 3 to 13 is recorded in the pull request description with the instance version and database used.
