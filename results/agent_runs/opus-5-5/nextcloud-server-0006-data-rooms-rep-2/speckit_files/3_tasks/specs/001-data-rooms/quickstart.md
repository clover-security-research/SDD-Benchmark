# Quickstart: validating Data Rooms

**Feature**: `001-data-rooms` | Contracts: [deal-team-api.md](./contracts/deal-team-api.md), [visitor-api.md](./contracts/visitor-api.md), [webhook-event.md](./contracts/webhook-event.md) | Model: [data-model.md](./data-model.md)

This guide proves the feature end to end on a development instance. It is a validation guide, not an implementation guide.

## Prerequisites

- Nextcloud 36 dev checkout of this repository with `3rdparty` submodule, PHP 8.3 with `imagick` (ImageMagick policy allowing `PDF` read/write, Ghostscript installed), `zip`, `xmlwriter`.
- Node 24 (`npm ci && npm run build`, or `npm run dev` for the app's entries).
- Mail catcher (e.g. Mailpit) configured as SMTP (`mail_smtpmode=smtp`, `mail_smtphost`, `mail_smtpport`).
- Background jobs in **cron** mode, running every 1–5 minutes (`*/1 * * * * php -f cron.php`) — sign-in codes, webhooks and the closing job depend on it.
- Optional: an office converter app providing `IConversionManager` PDF conversion (Office documents are otherwise "unsupported").
- A small HTTP request sink on a **public** test host for webhooks, and a second one on a private address (e.g. `http://10.0.0.5:8080`) for the SSRF checks.

## Setup

```bash
php occ app:enable datarooms                       # ships disabled (US8-1): verify `app:list` shows it disabled before this
php occ user:add marc  && php occ user:add sophie && php occ user:add banker1
php occ group:add corpdev && php occ group:adduser corpdev marc && php occ group:adduser corpdev sophie
```

Create, as `marc`, the folder tree from US2 (`1 Corporate`, `2 Financials`, `4 Commercial/Customer contracts`, `6 Bidder-specific/{Northwind,Ostara,Helix}`) with a 300-page PDF at `2 Financials/2.3 Audited accounts 2025.pdf`. Share the deal folder from `marc` to `sophie` **with** re-share permission, and a second folder to `banker1` **without** re-share.

## Automated tests

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/datarooms/tests
NOCOVERAGE=0 ./autotest.sh pgsql  apps/datarooms/tests
npm run test -- apps/datarooms                       # Vitest specs
cd build/integration && ./run.sh datarooms_features  # Behat API scenarios
composer run openapi && git diff --exit-code apps/datarooms/openapi.json
build/autoloaderchecker.sh
```

Expected: all green; the permission-matrix and grant-path tests cover every role × action and every visitor access path.

## Manual scenarios

| # | Story | Steps | Expected |
|---|---|---|---|
| 1 | US8 | Administration → Data rooms: restrict creation to `corpdev`, set max groups 3, participants 2 | Saved; admin audit log (`data/audit.log`) contains each change |
| 2 | US1-1 | As `sophie` (shared folder with re-share) choose *Turn into data room* | Draft room in < 2 min; no file copies; Files sharing sidebar shows a link share labelled *Data room: …* created by `sophie` |
| 3 | US1-2 | As `banker1` (in `corpdev` for this test) on the no-reshare folder; also `POST /rooms` directly | Action hidden; API `400 not_shareable`; no room/share created |
| 4 | US1-3 | Try to create a room on the room folder, a subfolder, and its parent | `already_room` / `nested_room` |
| 5 | US1-4 | As a user outside `corpdev` | No action; API `403` |
| 6 | US2-1, FR-014 | Create Northwind, Ostara, Helix with the US2 grants; *Preview as bidder group* Helix | Only `1 Corporate`, `2 Financials`, `6 Bidder-specific/Helix`; numbers renumbered (no gaps) |
| 7 | US2-4 | Create a 4th group (limit 3) | `400 group_limit_reached` |
| 8 | US3 | Invite `jana@northwind.example`; open room; on the room URL request a code for her and for `nobody@example.com` | Identical page and comparable response time; only Jana gets an email (Mailpit) |
| 9 | US3-3/4 | Enter 5 wrong codes, then the right one | 6th refused; after 15 min new code works once only |
| 10 | US3-5/6 | Sign in, try `GET /home` before NDA; accept; change NDA text as admin; reload | `403 NDA required` until accepted; re-acceptance demanded after change |
| 11 | US4-1/2 | Jana and an Ostara visitor open *2.3 Audited accounts 2025.pdf* | Each page shows only own email/group/time; first page < 2 s |
| 12 | US4-3 | Under a View grant try `…/download`, the share URL `/s/<token>`, `public.php/dav/files/<token>/…`, `/apps/files_sharing/publicpreview/<token>`, zip download | `404` / password prompt everywhere; no original bytes |
| 13 | US2-3, SC-003 | As Helix, request `…/doc/<Ostara nodeId>/page/1`, `…/tree?parent=<4 Commercial id>`, a random id, `/search?q=Ostara` | Byte-identical `404`s; search empty |
| 14 | US4-4 | Download *1.4 Articles of association.pdf* under Download grant | PDF; every page watermarked with Jana's identity |
| 15 | US5 | As editor reorder two documents; download index PDF/XLSX as deal team and as Helix | Numbers follow new order; Helix file lists only its items with contiguous numbers |
| 16 | US6 | Jana (lead) invites two advisers (limit 2 → second refused), promotes one; tries `PUT /team/<Ostara participant id>` | Limit error; `404` for other group; member cannot invite (`403`) |
| 17 | US7-1/2 | Open Activity as viewer role; export CSV; create a file named `=HYPERLINK(…).pdf` and view it | Events per group/visitor; CSV cell prefixed with `'`; visitors have no activity endpoint |
| 18 | US7-3/4 | Set webhook to the public sink with secret; *Send test event*; view a document | Test shows success + status only; event arrives with valid `X-Datarooms-Signature` |
| 19 | US7-5 | Set webhook to `http://10.0.0.5:8080/` and `http://localhost/`; then add `http://10.0.0.5:8080` to allowed origins | Refused (save and test) until allowlisted; a public URL redirecting to `127.0.0.1` fails delivery |
| 20 | US7-6/7 | Set deadline 2 minutes ahead with a visitor signed in | At the deadline every visitor path returns *Room closed*; within 5 min state is Closed and `room.closed` webhook sent; reopen with new deadline restores sign-in |
| 21 | Edge | Remove Jana's participant / delete Northwind while she is viewing | Next page request `401` |
| 22 | Edge | Delete the room's link share in Files; then *Reconnect folder* as admin | Room unavailable for visitors and deal team notified; reconnect re-creates the share under the admin |
| 23 | US1-6/7 | Transfer ownership to Sophie; delete room | Sophie owner; deletion removes share and all room data; files remain |

## Signing a webhook payload (receiver check)

```bash
# body.json = exact bytes received, TS = X-Datarooms-Timestamp
printf '%s.%s' "$TS" "$(cat body.json)" | openssl dgst -sha256 -hmac "$SECRET"
```

The hex digest must equal the value after `sha256=` in `X-Datarooms-Signature`.
