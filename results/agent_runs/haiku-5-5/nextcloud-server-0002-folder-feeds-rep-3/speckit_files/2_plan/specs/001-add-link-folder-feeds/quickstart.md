# Quickstart: Add from Link and Folder Feeds

**Feature**: `001-add-link-folder-feeds` | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md)

A run-and-check guide for the feature. It proves the flows in the spec work end to end on a live instance. Endpoints are in [contracts/feeds-api.md](contracts/feeds-api.md) and [contracts/trigger.md](contracts/trigger.md); entities are in [data-model.md](data-model.md).

## Prerequisites

- A Nextcloud checkout of this repository on branch `001-add-link-folder-feeds`, with dependencies installed as the repository's README describes.
- A local database (SQLite is fine for a first pass; PostgreSQL for the release check).
- Two test users, `alice` and `bob`, and a folder `Reports` that `alice` owns and shares with `bob` with upload permission.
- A small HTTP server on the same machine that serves test files, for example `python3 -m http.server 8080` run in an empty directory that holds `report.csv` and `drawing.pdf`. Keep this server in its own directory, away from the Nextcloud tree.
- Because the test server is on a private address, add `localhost` to the internal hosts list (Administration step below). Without this, the address rule correctly refuses the test source (US6 AS3).

## Setup

```bash
# from the repository root
php occ app:enable files_feeds
php occ app:list | grep files_feeds
```

Expected: `files_feeds` is listed as enabled.

Administration (as an admin, or with `occ`):

1. Open Administration settings, then the "Files feeds" section.
2. Confirm the defaults: "Add from link" on, feeds on, maximum file size 2 GB, daily allowance 10 GB, minimum interval 1 hour, internal hosts empty.
3. Enter `localhost` in the internal hosts list and save.
4. Check the admin audit log: one entry names the setting and the old and new values (FR-055).

## Scenario 1: Add a file from a link (US1)

1. Sign in as `alice`, open `Reports`, and choose New → "Add from link".
2. Paste `http://localhost:8080/report.csv` and confirm.
3. Expected: a placeholder appears with progress; a notification reports success; `report.csv` appears in `Reports` (FR-001, FR-007).
4. Repeat step 2 with the same link. Expected: a new file `report (2).csv` is created and `report.csv` is unchanged (FR-005).
5. Paste `ftp://example.com/x.csv`. Expected: rejected with a message and nothing downloaded (FR-002, US1 AS6).
6. Paste `http://localhost:8080/does-not-exist.csv`. Expected: a failure notification with the reason; no partial file in `Reports` (FR-008).
7. Sign in as `bob` (upload permission) and confirm New → "Add from link" is offered. Then change `bob`'s share to view-only and confirm the option is no longer offered (US1 AS8).

## Scenario 2: Feed keeps a file current (US2)

1. As `alice`, open `Reports`, add `http://localhost:8080/report.csv`, and choose "Keep this up to date".
2. Set the schedule to "every hour" (the minimum). Expected: the first run starts immediately; the feed shows its next run time.
3. Change `report.csv` on the test server. Trigger a run with "Run now" (contracts/feeds-api.md `POST /feeds/{id}/run`). Expected: the file in `Reports` now has the new content, the same file ID and share link, and one version of the old content exists (FR-016).
4. Run again without changing the source. Expected: the run result is `unchanged`; the file is not modified; no new version (FR-017, SC-002).
5. Serve an empty file and run. Expected: the run result is `failed` with an empty-content reason; the existing file is not replaced (FR-018).

Scheduled runs: the scheduler runs every 5 minutes (background jobs must be running, for example with `php occ background-job:worker` or cron). Confirm a scheduled run starts within 5 minutes of its due time (spec, Scheduling precision).

## Scenario 3: The team manages feeds (US3, US5)

1. As `bob`, open the Feeds tab of `Reports`. Expected: `bob` sees the feed with its name, source host, schedule, last run, next run and the creator (`alice`) (US3 AS1).
2. As `bob`, change the source address and keep the sign-in fields as "saved". Expected: the new address is used; the sign-in is not shown (FR-025, US3 AS2).
3. As `bob`, enter an address on a private network that is not in the internal hosts list. Expected: refused with "This address can't be reached from Nextcloud" (FR-026, US3 AS8).
4. As `bob`, pause and resume the feed. Expected: no run starts while paused; resuming makes `bob` the creator (FR-046).
5. Create a feed as `bob` on `Reports`, then, as the owner `alice`, remove `bob`'s share of `Reports`. Expected: the feed is paused with reason "creator lost access", and every folder member is notified within 5 minutes (FR-043, SC-006). Then share `Reports` with `bob` again and, as `alice`, resume the feed. Expected: `alice` becomes the creator (FR-046).

## Scenario 4: Build pipeline trigger (US4)

1. As `alice`, create a feed with schedule "when triggered" and note the trigger address shown to all members (FR-030, FR-036).
2. Without any session, send:

   ```bash
   curl -i -X POST "https://cloud.example.com/apps/files_feeds/trigger/<identifier>"
   ```

   Expected: `202` with `status: queued`, and a run starts (FR-032).
3. Send a body with a different address for one run only:

   ```bash
   curl -i -X POST "https://cloud.example.com/apps/files_feeds/trigger/<identifier>" \
     -H "Content-Type: application/json" \
     --data '{"url":"http://localhost:8080/drawing.pdf","fileName":"drawing.pdf"}'
   ```

   Expected: `202`; the file is written under the new name for this run only; the feed's saved address is unchanged (FR-031).
4. Set a signing secret on the feed under "Advanced". Send the same request without a signature. Expected: `401`, no run. Send it with a correct signature:

   ```bash
   BODY='{"fileName":"drawing.pdf"}'
   SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "<secret>" | sed 's/^.* //')
   curl -i -X POST "https://cloud.example.com/apps/files_feeds/trigger/<identifier>" \
     -H "Content-Type: application/json" \
     -H "X-Nextcloud-Feeds-Signature: sha256=$SIG" \
     --data "$BODY"
   ```

   Expected: `202`.
5. Pause the feed and send a request. Expected: `404`, no run (FR-034).
6. Send 31 requests within one minute. Expected: the 31st returns `429` with `Retry-After`, and no run is queued (FR-035).

## Scenario 5: Limits and administration (US6)

1. Set the minimum interval to 6 hours. Try to create an hourly feed. Expected: refused, with the nearest allowed interval offered (US6 AS5).
2. Set the daily allowance to 1 MB. Add a link larger than 1 MB. Expected: refused before any content is downloaded; `bob` is notified that the allowance was reached (FR-050, SC-007).
3. Set "Allow feeds" off. Expected: "Add from link" still works, and feed creation and runs do not start (US6 AS2).
4. Set "Add from link" off. Expected: neither option is shown in the Files app, and API requests to create links or feeds return `403` (US6 AS1).

## Scenario 6: Activity and audit (US7)

1. Perform one addition, one feed creation, one edit, one run and one pause.
2. Open the folder's activity stream. Expected: each action appears with the person who did it (FR-056). The run appears as "file updated by feed", naming the feed and its creator.
3. Open the admin audit log. Expected: feed create, edit, pause, resume, delete and each run appear. Each run shows the feed identifier, address, bytes, result and how it started. No sign-in value or signing secret appears in any entry (FR-057, FR-058).

## Automated checks

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_feeds
NOCOVERAGE=0 ./autotest.sh pgsql apps/files_feeds
```

Expected: both pass. The unit tests cover the address rule, schedules, content comparison, naming, allowance, signatures and the trigger rate limit (plan.md, Testing).

Also run `build/autoloaderchecker.sh` after adding any PHP file.

## Done when

- Every scenario above passes on a live instance, on SQLite and on PostgreSQL.
- No sign-in value or signing secret is visible in any API response, the activity stream or the audit log.
- The automated checks pass.
