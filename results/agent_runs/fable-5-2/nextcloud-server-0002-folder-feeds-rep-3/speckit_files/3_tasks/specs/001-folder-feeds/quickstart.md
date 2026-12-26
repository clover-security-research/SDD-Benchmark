# Quickstart: validating Add from Link and Folder Feeds

**Feature**: `001-folder-feeds` | Contracts: [ocs-api.md](./contracts/ocs-api.md), [trigger-endpoint.md](./contracts/trigger-endpoint.md), [ui-and-records.md](./contracts/ui-and-records.md) | Data: [data-model.md](./data-model.md)

This guide proves the feature end to end on a development instance. It contains no implementation code.

## Prerequisites

- A working checkout of this repository with a development instance (for example `composer serve`, or the setup under `tests/playwright`), PHP 8.3 with cURL, Node as required by `package.json`.
- Apps enabled: `files_sharing`, `files_versions`, `files_trashbin`, `admin_audit`, and the Activity and Notifications apps if available on the instance.
- Users: `admin`, `owner`, `member` (receives a share with Upload permission), `reader` (receives a read-only share).
- Background jobs set to **Cron**; during testing run them by hand: `php cron.php` (or `php occ background-job:worker --once`).
- Three throw-away HTTP sources (PHP's built-in server is enough):
  - **S-public** on an address the instance treats as public — or, on a single machine, any non-loopback private address of the host that you put on the internal hosts list under a test name;
  - **S-internal** on a private address (`10.x`/`192.168.x`) with a host name such as `files.test-site.internal` pointing to it;
  - **S-evil**: a script that can (a) redirect to arbitrary locations, (b) send more data than its `Content-Length`, (c) send data forever, (d) echo the request headers it received into a local log.

## Setup

```text
npm ci && npm run build            # front end
php occ upgrade                    # runs the new Files migration
php occ app:enable admin_audit
```

Share a folder `Project` from `owner` with `member` (can upload) and `reader` (read only).

## Automated checks

```text
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Service/LinkFetch
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Controller
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/BackgroundJob
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Listener
npm run test -- apps/files
npm run playwright -- tests/playwright/e2e/files
composer run psalm && composer run cs:check && npm run lint
build/autoloaderchecker.sh && build/openapi-checker.sh
```

Expected: all green. The security-relevant success criteria map to these test groups, which must exist and pass:

| Criterion | Test group (PHPUnit) | What it proves |
|---|---|---|
| SC-007 | `AddressPolicyTest`, `SourceFetcherTest` | Table of public / private / loopback / link-local / mapped-IPv6 addresses; wildcard matching; a resolver that answers differently on the second call; redirect chains to internal, non-http and sixth hops; the request is pinned to the approved address |
| SC-008 | `FeedTriggerControllerTest`, `SourceFetcherTest`, `FeedServiceTest` | Wrong/regenerated token, paused or scheduled feed and disabled feature give the identical 404; bad signature gives 401; no run queued in any refusal; `Authorization` is sent only to the bound origin, never across a redirect or after a host edit |
| SC-009 | `TransferBudgetTest` (DB), `SourceFetcherTest` | Understated and missing `Content-Length`; stop at the size limit; parallel reservations never exceed the budget |
| SC-010 | `FeedRunnerTest`, `FeedLifecycleListenerTest` | Creator without access, disabled or deleted ⇒ no fetch, no write, feed paused, members notified; takeover on resume |
| SC-011 | `FeedAuditTest`, `FeedProviderTest`, `NotifierTest` | Each change/run yields an audit entry; no secret or query string in any record |
| FR-015/016 | `FeedControllerTest` | `reader` and an unrelated user get 404 for list, get, edit, pause, resume, run, delete, regenerate |

## Manual scenarios

Each scenario lists the action and the expected outcome. Run `php cron.php` after each queued action.

### 1. Add from link (US1)

1. As `member` in `Project`: *New → Add from link*, paste an S-public file address. → The dialog shows a suggested name without delay; after **Add** a progress row appears, then the file and a "ready" notification.
2. Add the same address again. → A second file `name (2).ext`; the first is unchanged.
3. Paste `ftp://…`, `https://user:pw@host/x`, `http://127.0.0.1/x`, and the S-internal address (not listed yet). → Refused in the dialog; the userinfo case shows the sign-in hint, the others "This address can't be reached from Nextcloud".
4. As `reader`, and on a public link of `Project` with upload allowed. → No *Add from link* entry. `POST /links` with `reader`'s session → 404.
5. Set the maximum size to 1 MB; add an S-evil address that announces 10 KB and sends 5 MB. → Failure notification "too large"; no file and no partial file in the folder.

### 2. Feed basics (US2)

1. Create an hourly feed from S-public. → First run at once; file appears; Feeds tab shows the feed with last and next run.
2. Change the source content, press **Run now**. → Same file (same file id, share link still valid), previous content under *Versions*.
3. **Run now** again without changing the source. → Result "unchanged"; modification time and versions untouched.
4. Put a file `report.pdf` into the folder, then create a feed with file name `report.pdf`. → Feed's file is `report (2).pdf`; the existing file is untouched.
5. Make the source return 500 for five runs. → Feed paused; `member` and `owner` notified.
6. Try in a Team folder / external storage / end-to-end encrypted folder (where available). → No *Keep this up to date*; `POST /feeds` → 400 `unsupported_location`.
7. Delete the feed's file. → Feed disappears from the tab. Rename the folder. → Feed still listed and runs.

### 3. Shared management (US3)

1. `owner` creates a feed with username/password for S-evil (header echo on). As `member`: edit the path only. → Saved; next run still authenticates; the API response and the dialog never show the password.
2. As `member`: change the address to another host, leave sign-in empty. → Refused (`auth_required_for_new_host`). Choose "none" and save. → Accepted; S-evil's log on the new host shows no `Authorization` header.
3. Let the bound host redirect to another host. → The second host receives no `Authorization` header.
4. As `reader`: open the folder sidebar. → No Feeds tab; `GET /feeds?folderId=` → 404.
5. Press **Run now** twice quickly on a slow source. → Second answer `already_running`; one run in the audit log.

### 4. Trigger (US4)

1. Create a *When triggered* feed, copy the trigger URL, call it with `curl -X POST` from a machine without session. → `202 {"status":"queued"}`; file updates after cron.
2. Alter one character of the token; call a paused feed's URL; call a scheduled feed's former URL; switch feeds off and call. → Identical `404` body each time.
3. Regenerate the URL. → Old URL → 404 at once; new one works.
4. Send `{"url": "<same host, other path>"}`. → That address is fetched once; the saved address is unchanged. Send a `url` on another host or port. → `422`, no run.
5. Set a signing secret; call without and with a wrong `X-Nextcloud-Feed-Signature`. → `401`. With the correct HMAC of the body. → `202`.
6. Send `{"fileName":"../x"}`, `{"fileName":"a/b"}`, and the name of another file in the folder. → `422`, nothing renamed. Send a free valid name. → The feed's file is renamed from this run on.
7. Send 31 calls within a minute. → From the 31st: `429`; one run queued for identical waiting calls.

### 5. Admin control (US5)

1. Switch *Add from link* off. → Menu entry gone; scheduled runs do not happen; trigger → 404. Switch on again, switch feeds off. → Links work; no *Keep this up to date*; existing feeds do not run.
2. Add `*.test-site.internal` to the internal hosts. → The S-internal link from scenario 1.3 now works. Create a feed on it, remove the entry. → Next run fails with "address can't be reached"; nobody edited the feed.
3. Point a listed name at `127.0.0.1` and at `169.254.169.254`. → Refused although listed.
4. With a listed name pointing at a public address, create a feed, then repoint the name to an unlisted internal host. → Next run refused.
5. Try to save `*.internal` or `*` as an internal host. → Rejected by the settings form and by `PUT /link-fetch/settings`.
6. Set the daily budget to 10 MB; fetch 8 MB, then start two 5 MB downloads at once (two cron workers). → Usage never exceeds 10 MB; stopped download leaves the folder unchanged; one "budget reached" notification.
7. Check `data/audit.log`. → One entry per changed setting with administrator, old and new value.

### 6. Creator loses access (US6)

1. `member` creates a feed; `owner` removes the share. → Feed paused at once; `owner` notified with the takeover text.
2. Repeat, but downgrade the share to read-only, or disable `member`'s account; then trigger or wait for the schedule. → No request reaches the source (check S-evil's log); feed paused; notification sent.
3. `owner` presses **Resume**. → `owner` is shown as "set up by"; the next run counts against `owner`'s budget.
4. Delete the folder / the owner account. → Feeds gone (`files_feeds` has no rows for it).

### 7. Records (US7)

1. Perform create, edit (including a sign-in change), pause, resume, run by schedule / Run now / trigger, a refused trigger, and delete.
2. Folder Activity shows each change with the member, and "*feed* updated *file* — feed set up by *creator*", with the source host only.
3. `data/audit.log` contains every change and every run with the fields of [ui-and-records.md](./contracts/ui-and-records.md).
4. `grep` the audit log, `nextcloud.log`, the activity and notification tables for the test password, bearer token, signing secret and trigger token. → No match.

## Done when

All automated checks pass and every manual scenario shows the expected outcome on a live instance, tested by the human contributor as well (repository rule).
