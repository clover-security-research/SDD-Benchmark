# Quickstart: Validating Data Rooms

**Feature**: `001-data-rooms` | **Plan**: [plan.md](./plan.md)

How to prove the feature works end to end. Endpoints and payloads are in [contracts/](./contracts/);
tables and rules in [data-model.md](./data-model.md).

## Prerequisites

- Nextcloud 36 dev checkout (this repository) with the `3rdparty` submodule and `npm ci` done.
- PHP 8.3+ with `imagick` (Ghostscript installed, ImageMagick policy allowing `PDF` read) and `gd`.
- LibreOffice (`soffice`) on the server, or an `IConversionManager` provider, for Office documents.
- Outgoing mail to a catcher (e.g. Mailpit on `localhost:1025`; `mail_smtpmode=smtp`).
- Background jobs in `cron` mode, or run `php cron.php` manually where noted.
- A test HTTP endpoint for the webhook (e.g. a local request catcher) — add its host to the Data rooms
  allow-list since it is local.

```bash
git submodule update --init
npm ci && npm run build            # builds apps/datarooms entries from vite.config.ts
php occ app:enable datarooms
php occ user:add marc; php occ user:add sophie; php occ user:add banker1
php occ config:system:set mail_smtpmode --value=smtp
php occ config:system:set mail_smtphost --value=localhost
php occ config:system:set mail_smtpport --value=1025
```

## Automated tests

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/datarooms/tests     # PHP unit + mapper tests
NOCOVERAGE=0 ./autotest.sh pgsql  apps/datarooms/tests
npx vitest run apps/datarooms                               # Vue/TS unit tests
cd build/integration && ./run.sh datarooms_features/        # Behat isolation scenarios
build/autoloaderchecker.sh                                  # after adding PHP files
build/openapi-checker.sh                                    # openapi.json in sync
```

Expected: all green. The isolation suites (grant resolver, visitor middleware, *My team* scoping,
download policy, CSV escaping, webhook destination policy) must include a test for every FR listed
in the plan's "Security-critical requirements" table.

## Manual scenarios (live instance)

| # | Steps | Expected |
|---|---|---|
| 1 Room creation (US1) | As *marc*, share folder *Project Falcon* from *admin* to *marc* **with** re-share; in Files choose *Turn into data room*; enter name, deadline, NDA | Room in *Draft* in < 2 min; files unchanged (`occ files:scan` shows no change); marc is owner/admin |
| 2 Refusals (US1-2/3) | Repeat with a share **without** re-share; then on a subfolder of the room | Refused with explanation; no room row |
| 3 Deal team (US1-4) | Add sophie as admin, banker1 as editor; try removing last admin | Changes immediate; last-admin removal refused; entries in `data/audit.log` (enable `admin_audit`) |
| 4 Grants & isolation (US2) | Create groups *Northwind*, *Ostara*; grant *2 Financials* Download and *4 Commercial/Customer contracts* View to Northwind only; *Preview as bidder group* | Preview shows exactly those folders (plus *4 Commercial* as navigation-only); no events recorded |
| 5 Sign-in (US2-4..8) | Open room; invite `jana@northwind.example`; open visitor URL in a private window; request code; check mail catcher; enter wrong code 5×, then correct | Code mail arrives; 6th attempt refused for 15 min; uninvited address shows same message, no mail, similar timing |
| 6 NDA gate | Sign in, call `GET …/visitor/{token}/tree` before accepting | `403 nda_required`; after acceptance tree loads; change NDA text → re-acceptance required |
| 7 Guessing (FR-011) | As Jana, request tree/document/page/download for an Ostara-only folder's file id and for a random file id; try `/s/<anything>` and `public.php/dav` | All return identical 404; no share exists for the room folder (`occ sharing:list` / `oc_share` empty for it) |
| 8 Watermark (US3) | Open a PDF as Jana and as an Ostara visitor; download under Download grant; try download under View | Each page shows own email/group/time; downloaded PDF watermarked on every page; View → 403 |
| 9 Viewer hardening | In the viewer try text selection and Ctrl+P | Nothing selectable; print preview blank |
| 10 *My team* (US4) | As Jana (lead), invite two colleagues; tamper request body/path with another participant id from Ostara | Invites succeed; tampering → 404, nothing changes; group limit enforced |
| 11 Index (US5) | As banker1 reorder folders; download index PDF/XLSX as banker1 and as Jana | Numbers follow order; Jana's index shows only granted items with same numbers (gaps) |
| 12 Activity & CSV (US6) | View activity as banker1; export CSV; name a document `=HYPERLINK("x")` and view it | Events per group/visitor; CSV cell prefixed with `'` |
| 13 Webhook | Set URL to catcher + secret; trigger view; verify HMAC; stop catcher; check retries via `occ background-job:list`; set URL `http://127.0.0.1:9/` without allow-list | Signed JSON delivered; after 3 failures status `failed`; local URL refused at save |
| 14 Deadline (US6-6) | Set deadline 2 minutes ahead; wait; run `php cron.php` | Room *Closed* ≤ 5 min; visitor sees *Room closed*; `room.closed` event + webhook |
| 15 Removal (SC-008) | While Jana is signed in, remove her (or the group, or delete the room) | Next request → signed out / not open; folder untouched after room delete |
| 16 Admin settings (US7) | Restrict creators to a group; change defaults | Files action hidden for others, direct `POST /rooms` → 403; audit log entries |

## Performance check (SC-006)

Upload a 300-page PDF into a granted folder, open the room (preparation job runs: `php cron.php`),
then measure page 1 loads for 20 requests:

```bash
for i in $(seq 20); do curl -s -o /dev/null -w '%{time_total}\n' -b cookies.txt \
  "https://localhost/apps/datarooms/r/$TOKEN/documents/$FILEID/pages/1?width=1600"; done | sort -n | tail -2
```

Expected: p95 < 2 s.
