# Quickstart: Validate Data Rooms

Proves the feature end to end. Details are in the [contracts](./contracts/) and the [data model](./data-model.md).

## Prerequisites

- A development instance of this checkout: PHP 8.3 or later, Node 24, `git submodule update --init`
- PHP `imagick` with PDF support and Ghostscript, `gd` with FreeType, and LibreOffice for Office files. ImageMagick's `policy.xml` must allow reading PDF.
- A mail catcher such as Mailpit, configured under *Administration settings → Basic settings*
- The instance reachable under the same host for two separate browser profiles

## Setup

```bash
bash build/autoloaderchecker.sh        # after adding PHP files
npm ci && npm run build
php occ app:enable data_rooms
php occ user:add marc; php occ user:add sophie; php occ user:add lena
php occ background-job:worker          # or run cron.php every 5 minutes
```

As Lena, create *Project Falcon* with the folders *4 Commercial* and *6 Bidder-specific* (containing *Northwind* and *Ostara*), a 300-page PDF, a DOCX, a PNG and a ZIP. Share it with Marc including permission to share.

## Automated checks

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/data_rooms/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/data_rooms/tests
npx vitest run apps/data_rooms
(cd build/integration && ./run.sh data_rooms_features)
npx playwright test tests/playwright/e2e/data_rooms
composer run cs:check && composer run psalm && composer run psalm:security
build/openapi-checker.sh
npm run lint && npm run stylelint
```

All must pass. A new app must not add entries to the Psalm baselines.

## Scenarios

### 1. Open a room (US1)

1. As Marc, choose **Turn into data room** on the folder and set a deadline.
   **Expect** a Draft room in under 2 minutes, unchanged files and file ids, and a notification for Lena.
2. Repeat with a folder shared without permission to share, with a subfolder of the room folder, and with `POST /rooms` directly.
   **Expect** refusals and no new rows.
3. Hand the room to Sophie, remove Marc and disable his account.
   **Expect** that the room still works.
4. As Lena, end the room.
   **Expect** *Room closed* for visitors, and that Sophie cannot reopen it until Lena allows it.

### 2. Separation of groups (US2), the most important check

1. Create Northwind, Ostara and a third group with different grants, including *No access* on a subfolder and a grant only on *6 Bidder-specific/Northwind*.
2. For each group, collect everything a signed-in visitor can get: tree, index files, document details, pages, downloads, error bodies.
   **Expect** no name, number, count or id of anything not granted, no name *Bidder-specific*, and no other group.
3. Request each hidden file id and an id that does not exist.
   **Expect** byte-identical 404 answers.
4. Try the room token on `/s/{token}`, `/public.php/dav/files/{token}`, `/public.php/webdav`, `/apps/files_sharing/publicpreview/{token}` and the OCS share API.
   **Expect** "not found" everywhere.
5. Open a document, remove the grant, turn the page.
   **Expect** a refusal.
6. Compare **Preview as bidder group** with step 2.
   **Expect** the same tree, and no new activity.

### 3. Sign-in and NDA (US3)

1. Request codes for an invited and an uninvited address, 20 times each.
   **Expect** the same answers and no clear difference in time; mail only for the invited address.
2. Enter 5 wrong codes, request a new one and enter it correctly.
   **Expect** a pause of 15 minutes, for both addresses alike. Send 20 wrong codes in parallel: at most 5 are compared.
3. Reuse a code; use one after 10 minutes.
   **Expect** a failure.
4. Before accepting the NDA, call every content endpoint.
   **Expect** 403 `nda_required`. Publish a new version and repeat with the running session: the same.

### 4. Watermarks (US4)

1. Let visitors from two groups open the same PDF, DOCX and PNG, one after the other and at the same time, in the *same* browser profile as well.
   **Expect** that each page shows only the current reader, also after the service worker is active.
2. Download the PDF and the DOCX.
   **Expect** a PDF with a watermark on all pages. Text extraction finds no original text.
3. Request the download with a View grant.
   **Expect** 403.
4. Stop LibreOffice and open a new DOCX; open a password-protected PDF.
   **Expect** a clear message and no original.
5. Measure the first page of the 300-page PDF with 40 parallel visitors.
   **Expect** under 2 seconds in 95% of openings, and each page rendered once.

### 5. Index (US5)

Reorder items and download both index formats as deal team and as two groups. **Expect** the same number for the same document, and only granted documents in each group's file. Name a file `=1+1.pdf`; **expect** it as text in XLSX and CSV.

### 6. My team (US6)

As a lead, invite, promote and remove people. Then use participant ids of another group, add a `groupUid` to the request, exceed 25 participants, and remove the last lead. **Expect** 404, no effect, `limit_reached` and `last_lead`. Invite someone from Ostara: **expect** an ordinary success for the lead and a visible overlap for room admins.

### 7. Activity and closing (US7)

Compare known actions with Activity and CSV. Set a deadline one minute ahead **with cron stopped**. **Expect** that the first request after the deadline is refused. Start cron: the room is stored as closed and `room.closed` is sent once.

### 8. Webhook (US8)

1. Point the webhook at a public test receiver.
   **Expect** every event type with a valid signature.
2. Try `http://127.0.0.1`, `http://[::1]`, `http://169.254.169.254`, a name that resolves to a private address, a public address that redirects to one, and a name whose address changes between saving and delivery; repeat with `allow_local_remote_servers` set to true.
   **Expect** no connection to the internal target and "approval needed".
3. Approve the host as instance admin.
   **Expect** delivery; a redirect from it to another internal host is still refused.
4. Stop the receiver.
   **Expect** retries after 2, 10 and 30 minutes, then a visible failure, with no delay for visitors.
5. Search API answers and logs for the secret.
   **Expect** nothing.

### 9. Administration (US9)

Limit room creation to a group and call the API from outside it: **expect** 403. As a delegated administrator, change a default: **expect** an audit entry. Then try to change the approved hosts through the app's API and through the provisioning API: **expect** refusals.

### 10. Delete

Delete the room. **Expect** no rows with its id in any `data_rooms*` table, no pages in app data, refused visitors, and the folder unchanged.
