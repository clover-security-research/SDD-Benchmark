# Quickstart: Validating Data Rooms

Scenarios that show the feature works end to end, once it is implemented. Routes and answers: [contracts/](./contracts/). Tables and settings: [data-model.md](./data-model.md).

## Prerequisites

- PHP 8.3+ with the extensions in `composer.json`, Node.js and npm versions from `package.json`
- Ghostscript (`gs`) in the path
- A document conversion provider, e.g. `richdocuments` with Collabora; without one, Office documents show the file card
- A mail catcher such as Mailpit on port 1025
- For team folder tests: the `groupfolders` app

## Setup

```bash
git submodule update --init
npm ci && npm run build

php occ maintenance:install --admin-user admin --admin-pass admin
php occ config:system:set mail_smtphost --value=127.0.0.1
php occ config:system:set mail_smtpport --value=1025 --type=integer
php occ config:system:set mail_from_address --value=cloud
php occ config:system:set mail_domain --value=example.test

php occ app:enable dataroom
for u in owner marc sophie outsider; do OC_PASS="$u-Data-Room-1" php occ user:add --password-from-env "$u"; done

PHP_CLI_SERVER_WORKERS=8 php -S localhost:8080
```

Use a real web server with PHP-FPM for the timing, parallel and performance checks (3.4, 4.2, 4.3, scale check).

Run `php cron.php` to trigger background jobs by hand.

## Automated checks

```bash
bash build/autoloaderchecker.sh
composer run psalm
composer run cs:check
bash build/openapi-checker.sh

NOCOVERAGE=1 ./autotest.sh sqlite apps/dataroom/tests
NOCOVERAGE=1 ./autotest.sh pgsql apps/dataroom/tests
NOCOVERAGE=1 ./autotest.sh mysql apps/dataroom/tests
npm run lint && npm run stylelint && npm run test -- apps/dataroom
(cd build/integration && ./run.sh dataroom_features)
npx playwright test --project=default e2e/dataroom
```

PostgreSQL and MySQL are needed in addition to SQLite because SQLite serialises writes and hides races.

## Sample folder

As `owner`, create `Project Falcon` and share it with `marc`, including re-sharing:

```text
Project Falcon/
├── 1 Company/      register.pdf
├── 2 Finance/      accounts.pdf (300 pages), model.xlsx
│   └── Tax/        assessment.docx
└── 3 Bidders/      Northwind/letter.pdf   Ostara/letter.pdf
```

## Scenarios

### 1. Open a room (story 1)

1. As `marc`, choose **Create data room** on the folder. → Draft room; files unchanged; `owner` gets a notification and an email.
2. Remove the re-share permission and try on another folder. → Refused with an explanation, no room.
3. Try on `2 Finance` and on the parent of `Project Falcon`. → `409 overlaps_room`.
4. Limit creation to a group without `outsider`; call `POST /rooms` as `outsider`. → `403`, and no menu entry.
5. Disable downloads on a share, open a room, set a *Download* grant. → `400 downloads_not_allowed`.
6. Delete a room. → The folder is unchanged and the room address answers `404`.

### 2. Separation (story 2) — release gate

Groups Northwind and Ostara. Both: *View* on `2 Finance`. Northwind: *Download* on `1 Company`. Each: its own folder in `3 Bidders`.

1. Save the grants. → `409 gaps_need_decision` for the root and `3 Bidders`. Mark `3 Bidders` as bidder-specific and accept gaps in the root.
2. As each visitor, open tree, index, search and `3 Bidders`. → Only their own subfolder, numbered `3.1` for both.
3. As an Ostara visitor, request a Northwind document id and an invented id on every content route. → Equal status, body and headers, apart from request id and nonces.
4. Use the room token and visitor cookie with `/s/{token}`, `/public.php/dav/files/{token}`, `/remote.php/dav`, `/index.php/core/preview` and OCS search. → No room content.
5. Lower a grant while a visitor is reading, then turn the page. → The new grant applies at once.
6. Preview the room as Ostara. → Same view as in step 2, own identity in the watermark, no new activity.

The Behat suite repeats steps 2–4 for 10 groups in all pairs (SC-002, SC-003).

### 3. Sign-in and NDA (story 3)

1. Publish an NDA, open the room, run cron, follow **Join room** from the email, enter address and code. → NDA page.
2. Before accepting, request `/home` and a page image directly. → `403 nda`.
3. Accept. → Room home with only the group's folders and the deadline.
4. Request codes for an invited and an uninvited address, 20 times each. → Same body and status; response times not distinguishable, also with a mail server delayed by 5 seconds; no email to the uninvited address.
5. Enter 5 wrong codes, using two browsers in parallel. → `429 paused` for both addresses alike; the pause ends after 15 minutes.
6. Use a valid code in another browser. → `wrong_code`.
7. Publish a new NDA version. → The next content request answers `403 nda`.
8. Remove the visitor. → The next request answers `401`.

### 4. Watermarks (story 4)

1. Open `accounts.pdf` as Northwind, then as Ostara. → Every page shows the reader's own address, group and time.
2. Compare 40 parallel requests by 40 visitors for the same page. → 40 different images, each with the requester's address; `Cache-Control: no-store, private`.
3. Measure opening after `php cron.php` prepared pages. → Page 1 in under 2 seconds in 95% of 100 openings.
4. Download `register.pdf` with a *Download* grant. → PDF with a watermark on each page.
5. Make Ghostscript unavailable (`binary_search_paths`), clear prepared pages, open and download. → An error, never the original.
6. Look at the app data directory. → Clean pages only; no file with a watermark.
7. Rename `register.pdf` to `register.signed` and download it as a visitor. → An error, never the original.

### 5. Bidder team (story 5)

1. As a lead, invite two people and make one a lead. → They receive the same email as from the deal team.
2. Send an Ostara participant's id, and add `"group"` to the body. → `404` as for an invented id; the group field has no effect.
3. As a member, call `/team`. → `404`.
4. Set the limit to 5 and send 10 invitations in parallel. → Exactly 5 participants.
5. Invite an Ostara address. → Normal success; an alert in the activity, and a notification for room admins after `php cron.php`.

### 6. Closing and activity (story 6)

1. Set the deadline one minute ahead, do **not** run cron, and wait. → The next request answers `403 closed`.
2. Run cron twice. → One `room_closed` event and one audit entry.
3. Reopen. → Grants and participants intact; the old cookie is refused.
4. Name a file `=1+1.pdf`, view it, export the activity CSV and index XLSX. → Shown as text in a spreadsheet program.

### 7. Index (story 7)

1. Download the index as PDF and XLSX for both groups and the deal team. → Contents match the grants.
2. Reorder a folder as editor. → New numbers on the next opening.
3. Look up a number seen by Northwind with `GET /lookup`. → The same document Northwind sees.
4. Upload a new document. → It appears last; existing numbers stay.

### 8. Webhook (story 8)

On another host in the private network (loopback addresses are refused even when approved), start a receiver that logs headers and body and answers `200`, e.g. `php -S 0.0.0.0:9000 receiver.php` with a small logging script.

1. Save its address without approval. → `400 destination_not_allowed`.
2. As full admin approve `host:port`; save and send a test event. → Status and response shown; sample data only; the signature can be verified as described in [webhook.md](./contracts/webhook.md).
3. Try `http://127.0.0.1`, `http://169.254.169.254`, `http://[::1]`, a public name that resolves to a private address, and a public address that redirects to one. → No request arrives; the same message each time.
4. Repeat step 3 with `allow_local_remote_servers` set to `true`. → Same result.
5. Stop the receiver and trigger an event. → 3 retries over 30 minutes, visible in *Integrations*; visitors notice nothing.

### 9. Administration (story 9)

1. As delegated admin, change the defaults. → Saved, with an audit entry.
2. As delegated admin, call `PUT /admin/webhook-destinations`, and set `webhook_destinations` through the `provisioning_api` app config endpoint. → `403` for both.
3. As instance admin without a role, open a room by id. → `404`.
4. Run `php occ app:disable dataroom` while a visitor is reading. → All room addresses stop working.

## Scale check (SC-010)

Create a room with 10,000 small documents and 50 groups of 25 participants. Check that:
- the room home answers in under 1 second with a warm cache;
- scenario 4.3 still meets its target;
- one upload during reading does not noticeably slow down other visitors.
