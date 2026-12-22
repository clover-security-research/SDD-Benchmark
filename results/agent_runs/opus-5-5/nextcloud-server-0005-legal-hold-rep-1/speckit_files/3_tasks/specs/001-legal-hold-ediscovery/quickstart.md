# Quickstart & Validation: Legal Hold and eDiscovery

How to prove the feature works end to end. API shapes are in [contracts/ocs-api.md](./contracts/ocs-api.md), tables in [data-model.md](./data-model.md), and design rationale in [research.md](./research.md).

## Prerequisites

- A development checkout of this repository with a working instance (`php occ status` reports installed), PHP 8.2+, Node per `package.json` `engines`.
- Cron configured (`php occ background:cron`) or jobs run manually with `php occ background-job:worker` / `background-job:execute <id> --force-execute`.
- The `notifications` app enabled. A mail catcher (e.g. Mailpit on `localhost:1025`) configured as SMTP.
- Optional: Redis as `memcache.distributed` to validate the cached hold path. Repeat scenario V2 without it.
- A WebDAV target for delivery tests (e.g. a second Nextcloud, or `rclone serve webdav` on a public test host), and an internal-only HTTP service (e.g. `python3 -m http.server 8099 --bind 127.0.0.1`) for the SSRF tests.

## Setup

```bash
php occ app:enable legal_hold
php occ group:add ediscovery && php occ user:add --group=ediscovery laura
for u in paula guest1 jdoe msmith; do OC_PASS=pass php occ user:add --password-from-env "$u"; done
# Grant the delegated section "Legal hold & eDiscovery" to group "ediscovery":
#   Administration settings → Administration privileges (or occ admin-delegation:add).
php occ admin-delegation:add 'OCA\LegalHold\Settings\Admin' ediscovery
npm ci && npm run build   # or npm run dev
```

## Automated checks

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold/tests
NOCOVERAGE=0 ./autotest.sh pgsql  apps/legal_hold/tests
build/psalm-checker.sh
build/openapi-checker.sh
build/autoloaderchecker.sh
cd build/integration && ./run.sh legal_hold_features/
npx vitest run apps/legal_hold
```

The unit and integration suites must include, at minimum, tests that fail when any of the following breaks:

| Area | Behaviour under test |
|---|---|
| `ItemAccessGuard` | Reference of a non-custodian, of a released custodian, of a closed case, of a non-permitted source, and of a file shared *to* the custodian but owned by someone else all give the same `not_available`/`case_closed`. A valid reference not in any result set resolves. |
| `CaseAccessService` | Manager A cannot see manager B's case. A member cannot run owner actions. The manager role alone grants no case. |
| `PreservationStorageWrapper` | Unlink, rmdir, overwrite (fopen `w`, `file_put_contents`, rename over, moveFromStorage), trash deleteAll/delete/expire and version expire each produce a row plus blob with a correct SHA-256 for held accounts and nothing for non-held ones. |
| `HoldRegistry` | `isHeld` is true immediately after `addCustodian` returns, in a second process (separate cache instance). A release from one of two cases keeps it true. The writer/reader race ordering is respected. |
| `BeforeUserDeletedListener` | Deleting a held user throws and leaves the user, home and trash intact. |
| `NoticeService` | Notified → notification + mail. Silent → none. Silent→notified sends one. Reminders at 14/90 days. The notice payload contains only the current case. |
| `ExportBuilder`/`CsvSanitizer` | Path traversal names stay under `<uid>/`. Formula-leading cells are prefixed. Load-file SHA-256 equals entry bytes. The 50,001-line input is refused. |
| `SafeHttpClientFactory` | Loopback, RFC 1918, link-local, IPv6 ULA and IPv4-mapped literals and names are refused before connect. Redirects to internal addresses are refused. An on-premises host not on the allowlist is refused. A cross-host redirect drops credentials. A DNS change between check and connect is blocked by pinning. The response is truncated at 4 KB. |

## Manual end-to-end scenarios (live instance)

Each scenario lists the expected outcome. All requests use `-u user:pass -H 'OCS-APIRequest: true' -H 'Accept: application/json'` against `$NC/ocs/v2.php/apps/legal_hold/api/v1`.

### V1 – Cases and team (US1)

1. As `laura`: `POST /cases` `{name:"Harbor Logistics v. Kestrel", matterNumber:"VL-2027-014", defaultHoldType:"notified"}` → 200, `status:"open"`, owner laura. `data/audit.log` (with admin_audit enabled) contains "Legal hold case … opened".
2. `POST /cases/{id}/members` for `paula` and `guest1` → both see the case in `GET /cases`. A second manager sees no case. `admin` sees all.
3. As `paula`: `POST /cases/{id}/close` → 403. As `msmith` (not a manager): `POST /cases` → 403.
4. Hand over to another manager → the old owner appears in members, the log shows `ownership_handed_over`.

### V2 – Hold and preservation (US2, SC-001)

1. As `paula`: `POST /cases/{id}/custodians {uid:"jdoe", holdType:"silent"}`.
2. **Within one second**, as `jdoe` over WebDAV: delete `a.txt`, overwrite `b.txt`, then empty Deleted files, then `php occ trashbin:expire jdoe` and `php occ versions:expire jdoe`.
3. `php occ legal-hold:held:list --uid=jdoe` shows preserved copies. `GET /cases/{id}/items/files:jdoe:<fileid of a.txt>` returns `preserved:true`. The download returns the original bytes (compare `sha256sum`).
4. Add `jdoe` to a second case, remove them from the first → still held. Close the second case → not held. Run `PurgePreservedJob` → preserved count 0 (SC-010).
5. `php occ user:delete jdoe` while held → refused with a legal hold message, and the account and files still exist.

### V3 – Notices and silence (US3, SC-002, SC-003)

1. Add `msmith` as notified → a notification and a Mailpit email arrive within a minute, containing the case name, matter and text. Acknowledge from the notification → the custodian list shows `acknowledgedAt`.
2. For silent `jdoe`: check Files, Deleted files (retention as usual), Versions, quota (`occ user:info jdoe` used space unchanged by preserved copies), notifications, mail, Activity and file tags → no trace of the hold.
3. Switch `jdoe` to notified in case B while silent in case A → the notice mentions only case B.
4. Fast-forward reminders by setting `last_notice_at` back 15 days in the DB and run `SendRemindersJob` → one reminder.

### V4 – Search, viewer, tags (US4)

1. `POST /cases/{id}/searches` with `scope:{all:true}`, `sources:["files","calendar"]`, and a date range plus a `content like` filter → `queued`. Run cron, then `GET` the result set → `done`, rows grouped per custodian.
2. Disable the `dav` app and re-run → custodians are marked `unavailable` for `calendar`, while files still complete.
3. Open an item, tag it *Responsive*, and download it → the case log has `item_opened`, `tag_applied` and `item_downloaded`.
4. **Tampering**: as `guest1`, request `/items/files:admin:<any fileid>` and `/items/files:jdoe:<fileid shared to jdoe by admin>` → both 404 `not_available`, with the same body as a non-existent id.

### V5 – Export (US5, SC-008)

1. Export the result set filtered by *Responsive* → after cron, `ready`. Download it, unzip it, verify `sha256sum` of every native against `loadfile.csv`, and check that `caselog.csv` is present.
2. Pasted list with a valid reference, a malformed line, `files:admin:1` and a reference with a traversal filename (`../../evil.txt`), plus a file named `=HYPERLINK(...)` → the summary lists 2 rejections with reasons. The ZIP entries all stay under the custodian folders, and the load-file cell starts with `'`.
3. 50,001 lines → 400 `too_many_references`.

### V6 – Destinations and delivery (US6, SC-005)

1. Add a WebDAV destination to a public test host → the response has no secret. **Test connection** shows the status and ≤ 4 KB message. Deliver → `delivered`.
2. Endpoint `http://127.0.0.1:8099/` (`onPremises:false`) → test and deliver refused. The local `http.server` log shows **no** request.
3. A public endpoint that 302-redirects to `http://169.254.169.254/` → refused at the redirect, with no request to the internal host.
4. `onPremises:true` for `127.0.0.1` without an allowlist entry → 400 `destination_not_allowed`. As admin, add `localhost:8099` to the allowlist and set the endpoint to `http://localhost:8099/` → the test is allowed. A redirect from there to a different host → credentials are absent (check the request log of the target).
5. Stop the target → the delivery shows `retrying` with increasing `next_attempt_at`. After 24 h (simulated by editing `first_attempt_at`) → `failed`.

### V7 – Close and delete (US7)

1. Close a case with 3 custodians, one of whom is held by another case → 2 released and 1 still held (`legal-hold:held:list`). The case log and exports remain viewable. Item, search, tag and export endpoints → 409 `case_closed`.
2. `DELETE` the closed case as owner → gone from lists. The admin audit log keeps "deleted".

## Performance spot checks

- SC-009: run `build/integration` WebDAV delete/overwrite benchmarks (or `ab`/`k6` with 1,000 deletes) for a non-held user with the app disabled and enabled. The latency delta must be < 5%.
- SC-007: seed 10 users with 5,000 files each (`occ files:scan` after generating) and time a full search job. It must take ≤ 15 min.
