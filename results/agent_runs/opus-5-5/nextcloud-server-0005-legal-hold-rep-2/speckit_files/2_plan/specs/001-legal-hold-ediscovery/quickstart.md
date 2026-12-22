# Quickstart: Validating Legal Hold and eDiscovery

This guide checks the feature end-to-end on a live development instance. It complements the automated tests; it does not replace the contributor's own manual testing (AGENTS.md). API shapes are in [contracts/ocs-api.md](./contracts/ocs-api.md), and tables are in [data-model.md](./data-model.md).

## Prerequisites

- A development checkout of this repository with `3rdparty` initialised (`git submodule update --init`), `composer install` and `npm ci && npm run build`.
- A running instance (e.g. the nextcloud-docker-dev setup) with cron configured as **Cron** (so background jobs run via `php cron.php`).
- Apps enabled: `files_trashbin`, `files_versions`, `dav`, `admin_audit`, `notifications` (from the app store), and a mail server catching outgoing mail (e.g. MailHog in the dev setup).
- Accounts: `admin` (instance admin), `laura` (eDiscovery manager), `tom` (member), `priya` (guest/member), `mallory` (other eDiscovery manager), custodians `jdoe` (with email) and `asmith`, and a third account `bwayne` that is never a custodian.

```bash
occ app:enable legal_hold
occ group:add ediscovery && occ group:adduser ediscovery laura && occ group:adduser ediscovery mallory
# Settings → Administration → Administration privileges: delegate "Legal hold & eDiscovery / Case management" to group "ediscovery"
```

Helper for API calls (replace user/password):

```bash
api() { curl -s -u "$1" -H 'OCS-APIRequest: true' -H 'Content-Type: application/json' \
  "http://nextcloud.local/ocs/v2.php/apps/legal_hold/api/v1$2?format=json" "${@:3}"; }
```

## Automated tests

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold/tests
NOCOVERAGE=0 ./autotest.sh pgsql  apps/legal_hold/tests
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_trashbin/tests
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_versions/tests
NOCOVERAGE=0 ./autotest.sh sqlite apps/encryption/tests
NOCOVERAGE=0 ./autotest.sh sqlite apps/provisioning_api/tests
npx vitest run apps/legal_hold
build/autoloaderchecker.sh && composer run psalm -- apps/legal_hold && composer run cs:check
cd build/integration && ./run.sh legal_hold_features/
```

Expected: all green. `openapi.json` is regenerated without diff (`composer run openapi`).

## Scenario 1: Hold placement and preservation (US1, SC-001)

1. As `laura`: `api laura:pw /cases -X POST -d '{"name":"Harbor Logistics v. Kestrel","matterNumber":"VL-2027-014","defaultHoldType":"notified"}'` → `201`, `status: open`.
2. Add `jdoe` (notified) and `asmith` (`holdType: silent`) via `POST /cases/{id}/custodians`.
3. **Immediately** (within 1 s), as `jdoe` over WebDAV: delete `Documents/a.txt`, then overwrite `Documents/b.txt` with new content (`curl -T`).
4. Before adding the custodians, seed `jdoe` with trash and version items older than the retention period (`occ config:system:set trashbin_retention_obligation --value="auto, 1"`, then backdate `files_trash.timestamp`). Now run `occ trashbin:expire jdoe` and `occ versions:expire jdoe`. The old items are still there (expiry paused).
5. As `jdoe`: empty Deleted files.
6. Check: `occ legal_hold:held:list` lists `jdoe` and `asmith`, and `jdoe` has `preserved_bytes > 0`. In the DB, `legal_hold_preserved` has rows with reasons `deleted`, `overwritten`, `trash_purged`. Each row's `sha256` matches `sha256sum` of the original content.
7. Check: `jdoe` received an in-app notification and an email with case name, matter number, notice text and an Acknowledge action. Acknowledge via the notification. The case's custodian list shows `acknowledgedAt`, and the case log has `notice.acknowledged`.
8. As `bwayne`: `POST /notices/{jdoe's custodianId}/acknowledge` → `404`, and nothing changes.
9. **Failure path** (FR-015): make `data/jdoe/files_legalhold` read-only (`chmod 0555`), then delete a file as `jdoe`. The deletion fails, and an error is logged in `nextcloud.log`. Restore the permissions.

## Scenario 2: Silent hold is invisible (FR-012, SC-003)

As `asmith`, inspect Files (list, details sidebar, tags), Deleted files, Versions, Notifications, Activity, the mailbox, Personal settings (quota), and `PROPFIND /remote.php/dav/files/asmith/` with `quota-used-bytes`. Compare `quota-used-bytes` before and after preserving a large file. Expected: no difference other than the user's own deletions, no "legal hold" text or tag anywhere, and no Legal hold app icon in the navigation.

## Scenario 3: Need-to-know access (US2, SC-004)

1. `laura` adds members `tom` and `priya`. `mallory` creates her own case.
2. `GET /cases` as each user. `laura`, `tom` and `priya` see Harbor. `mallory` sees only her own case. `admin` sees both.
3. As `mallory`, call every case-scoped endpoint with Harbor's ID, plus a non-existent ID such as `999999`. The responses are byte-identical `404`s.
4. As `tom`: `POST /cases/{id}/members`, `/close` and `/handover`, and `DELETE /cases/{id}`. All return `404` (insufficient role).
5. `laura` removes `tom`. `tom`'s next `GET /cases/{id}/items/...` and export download return `404`.
6. `laura` hands over to `bwayne` (not a manager) → `400`; hands over to `mallory` with `keepAsMember: true` → `mallory` is owner and `laura` is a member.

## Scenario 4: Search, viewer and tags (US3, US4)

1. Seed `jdoe` with files containing "Harbor" modified in March–June 2026, plus a calendar event titled "Harbor call".
2. `POST /cases/{id}/searches` with sources `files, calendars` and filter `and(gte modified 2026-03-01, lte modified 2026-06-30, like name Harbor)`. Run `php cron.php` until `status: completed`.
3. Results list exactly the seeded items, grouped by custodian, with `itemRef` values like `files:jdoe:<fileid>`.
4. Disable `asmith` (or make the storage unavailable) and re-run the search. `asmith` is `incomplete` with a reason.
5. Open `GET /cases/{id}/items/files:jdoe:<fileid>`: properties, versions and tags are shown. Tag it `responsive`. Download the original via the download route. The case log has `item.opened`, `tag.applied` and `item.downloaded`.
6. As `jdoe`, delete that file. Re-open the item: `state: preserved_deleted`, and the download still works.
7. Open `files:bwayne:<bwayne's fileid>` as `laura` → `404`, and the case log has `item.access_refused`. Open `files:jdoe:<bwayne's fileid>` → `404` (not found).

## Scenario 5: Export (US5, SC-007)

1. `POST /cases/{id}/exports` with `{searchId, tag: "responsive"}`. Run cron until the status is `ready`. Download the ZIP via the download route.
2. Verify: `unzip -l` shows only `natives/<uid>/…`, `loadfile.csv` and `case-log.csv`. For every row, `sha256sum natives/...` equals `SHA256` in the load file.
3. Create a file named `..\..\evil:name?.txt` in a nested folder for `jdoe` and export it by reference. The archive entry stays under `natives/jdoe/`, and `OriginalName` contains the original name.
4. Paste references with one malformed, one unknown source, one non-custodian and one valid line. Only the valid one is exported, and the other three are returned as rejects with reasons.
5. Submit 50,001 lines → `400`/`413` with a clear message.
6. Set `export_retention_days` to `0` (or adjust `expires_at` in the DB), then run cron. The download returns `404` and the appdata archive is gone.

## Scenario 6: Destinations (US6, SC-008)

1. Start a test WebDAV server reachable on a public address (or a second Nextcloud instance with HTTPS). Create a `webdav` destination, run `/test` → `allowed: true` with status and response text. Deliver an export → `delivered`, and the archive is on the server.
2. Create destinations pointing to `https://127.0.0.1/`, `https://169.254.169.254/`, `https://10.0.0.5/` and a public URL that **redirects** to `http://127.0.0.1/`. Each `/test` → `allowed: false` with no remote content.
3. Add the internal host to the admin allow-list (admin settings), mark the destination `onPremises` and test again → allowed. Remove it from the allow-list → refused again.
4. `GET /cases/{id}/destinations` never contains the secret. A `PUT` without `secret` keeps working credentials.
5. Stop the WebDAV server and deliver. The status is `retrying`, `attempts` increases on each cron run, and the delivery becomes `failed` after 24 h (simulate by adjusting `first_attempt_at`).
6. Also set `allow_local_remote_servers => true` in `config.php` and repeat step 2. It must still be refused.

## Scenario 7: Release and cleanup (US7, SC-005, FR-018)

1. Add `jdoe` as a custodian of `mallory`'s case too. Close Harbor. `occ legal_hold:held:list` still lists `jdoe` with `released_at` empty. Run `occ background-job:execute` for `PurgeReleasedHolds` (force) → `jdoe`'s preserved copies remain.
2. As `admin`, try `occ user:delete jdoe` → exit `1` with the legal-hold hint. Try deleting via the Users settings page → the same message is shown.
3. Remove `jdoe` from `mallory`'s case. `released_at` is set. Re-add `jdoe` before the cleanup, then run the cleanup → nothing is removed. Remove again, run the cleanup → `data/jdoe/files_legalhold` is gone, the `legal_hold_preserved` rows are deleted, and the next `occ trashbin:expire jdoe` expires old items.
4. The closed Harbor case is still visible to `laura`/`priya` read-only. Item open/tag/export/search return `409`/`404` as specified.
5. `laura` deletes Harbor. `data/audit.log` (admin_audit) contains `legal_hold.case.deleted` and `legal_hold.hold.released` entries.

## Scenario 8: Encryption (edge case)

Enable server-side encryption (`occ encryption:enable`, default module, master key). Repeat Scenario 1, steps 3–5. Files under `data/jdoe/files_legalhold/blobs/` start with the encryption header (`HBEGIN`), and the item download (Scenario 4, step 6) returns the plaintext with a matching SHA-256.
