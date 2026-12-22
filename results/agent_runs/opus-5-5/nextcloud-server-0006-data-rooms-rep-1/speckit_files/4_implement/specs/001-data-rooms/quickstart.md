# Quickstart: Validating Data Rooms

**Feature**: `001-data-rooms` | **Plan**: [plan.md](./plan.md)

This guide proves the feature end-to-end on a development instance. Endpoint details are in [contracts/](./contracts/); tables in [data-model.md](./data-model.md).

## Prerequisites

- Nextcloud 36 dev checkout (this repository) with `3rdparty` submodule, PHP 8.3+, `imagick` extension with Ghostscript (PDF delegate), Node per `package.json`.
- Mail catcher (e.g. Mailpit on `localhost:1025`) configured as SMTP.
- Optional: Nextcloud Office / Collabora for Office → PDF conversion.
- System cron (`php cron.php` every 5 min, or run it manually below).
- A local HTTP receiver for webhooks (e.g. `python3 -m http.server`-style echo server, or a request-bin on a public host).

## Setup

```bash
npm ci && npm run build                     # builds data_rooms-* entries with the rest
php occ app:enable data_rooms               # app is shipped disabled (US8-1)
php occ user:add --password-from-env marc   # deal team
php occ user:add --password-from-env sophie
php occ user:add --password-from-env bob    # not allowed to create rooms
php occ group:add dealmakers && php occ group:adduser dealmakers marc && php occ group:adduser dealmakers sophie
```

As admin: Administration → *Data rooms* → allowed groups = `dealmakers`; verify the change appears in `data/audit.log` (enable `admin_audit`).

As another user `alice`, create folder `Project Alder` with the structure `1 Corporate/1.9 Board minutes`, `2 Financials`, `4 Commercial/Customer contracts`, `6 Bidder-specific/{Northwind,Ostara,Helix}` containing PDFs (one ≥ 300 pages), a DOCX, a PNG and a ZIP. Share it with `marc` **with** re-share, and with `bob` **without** re-share.

## Automated tests

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/data_rooms/tests
NOCOVERAGE=0 ./autotest.sh pgsql  apps/data_rooms/tests
cd build/integration && ./run.sh data_rooms_features/
npx vitest run apps/data_rooms
build/autoloaderchecker.sh && build/openapi-checker.sh && composer run psalm -- apps/data_rooms
```

Expected: all green; the Behat suite covers the isolation matrix below.

## Manual validation scenarios

| # | Story | Steps | Expected |
|---|---|---|---|
| 1 | US1 | As `marc`, Files → `Project Alder` → *Turn into data room*; name, deadline (+1 day), NDA; add `sophie` as admin | Room in *Draft* < 2 min; folder unchanged (`occ files:scan` shows no new files); `sophie` sees room settings |
| 2 | US1-2/4 | As `bob`, look for the action on the same folder; `curl` `POST /ocs/v2.php/apps/data_rooms/api/v1/rooms` with its `folderId` | Action absent; API `403`/`400 not_shareable` |
| 3 | US1-3 | Try to create a room on `Project Alder/2 Financials` | `409 nested_room` |
| 4 | US2 | Create groups Northwind, Ostara, Helix; grants: `1 Corporate` Download (all), `1.9 Board minutes` View (all), `4 Commercial/Customer contracts` View (Northwind, Ostara), each `6 Bidder-specific/<own>` View. Invite one address per group; open room | Grants listed; room *Open* |
| 5 | US3 | Open invitation mail for Northwind address, request code, enter it, accept NDA | Home with own tree, index, deadline; Activity shows sign-in and NDA acceptance (time, address, version) |
| 6 | US3-2 | Request a code for `nobody@example.com`; compare response body/status/timing (`curl -w '%{time_total}'`, 20 samples each) | Identical response, no mail, timing within noise |
| 7 | US3-3 | Enter 5 wrong codes, then the right one | Locked for 15 min (`429 locked`); same behaviour for an uninvited address |
| 8 | US2-1, SC-003 | As Helix visitor: browse, search "Customer", call `GET /files/<customer-contract-id>/pages/1`, `/download`, `/index.xlsx`; also try `/s/<anything>`, `/index.php/core/preview?fileId=<id>`, `public.php/dav/files/…` | Folder absent everywhere; every request `404`; index has no Customer-contracts or other bidder entries; generic routes return nothing |
| 9 | US2-2/3 | As Northwind: download a `1 Corporate` PDF; try download in `1.9 Board minutes` | First returns watermarked PDF; second `404`, no button |
| 10 | US4 | As Northwind and Ostara open the same page | Each sees own email/group/time; `Cache-Control: private, no-store`; text selection and Ctrl+P blocked |
| 11 | SC-002 | Open 300-page PDF once, then as another visitor measure time to first page (browser devtools, 20 openings) | p95 < 2 s |
| 12 | US5 | As Northwind lead invite 2 people, promote one; try `PUT /team/<Ostara participant token>` | Own changes apply; other group `404` identical to unknown token; deal team sees inviter |
| 13 | US6 | As `sophie` reorder `2 Financials` above `1 Corporate` | Numbers swap in tree and downloaded index for everyone |
| 14 | US7-3/4/5 | Set webhook URL `http://127.0.0.1:8080/` | Refused with "instance administrator must allow internal targets"; after enabling setting, test event shows status + ≤1 KB excerpt; signature verifies with the secret |
| 15 | US7-6 | Set deadline 1 minute ahead; wait; run `php cron.php` | Visitors get *Room closed* immediately after the deadline; `room.closed` delivered within 5 min; reopen restores sign-in |
| 16 | US3-7, FR-017 | Remove a signed-in visitor / delete their group | Next request `401`/sign-in page |
| 17 | FR-043 | Create an ordinary link share elsewhere; open it | Works unchanged |
| 18 | US1-7 | Delete the room | Folder and files intact; visitor tokens dead; tables empty for that room |

## Cleanup

```bash
php occ app:disable data_rooms
```
