# Quickstart: Validate Data Rooms

Checks that the feature works end to end. API details: [contracts/](./contracts/), fields: [data-model.md](./data-model.md).

## Prerequisites

- Nextcloud development instance from this checkout with submodule `3rdparty`, PHP 8.3+, Node 24
- `poppler-utils`; LibreOffice or an app that converts Office files to PDF
- A mail catcher (for example Mailpit) set as SMTP server
- Background jobs through cron
- PHP-FPM for the timing and webhook checks; repeat the timing check once under mod_php
- Brute-force protection and rate limits **on**, which development setups often switch off

## Setup

```bash
git submodule update --init
composer install
npm ci && npm run build
php occ app:enable datarooms admin_audit
php occ setupchecks
```

Accounts: `marc`, `sophie`, `folderowner`, `outsider`. As `folderowner`, create *Project Falcon* with subfolders `Finance`, `Legal`, `Bidders/Northwind`, `Bidders/Helix`, a 300-page PDF, a DOCX, a password-protected PDF and a ZIP file, and share it with `marc` including permission to share.

## Automated checks

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/datarooms/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/datarooms/tests
npm run test -- apps/datarooms
npm run lint && npm run stylelint
bash build/autoloaderchecker.sh
bash build/openapi-checker.sh
composer run psalm && composer run psalm:strict
npx playwright test tests/playwright/e2e/datarooms
(cd build/integration && ./run.sh datarooms_features)
```

All must pass. `VisitorRouteCoverageTest` fails if a visitor route has no declared stage; `VisitorIsolationTest` runs every visitor route with 10 groups.

`build/integration/run.sh` turns off brute-force protection and rate limits and sets `allow_local_remote_servers` to `true`. The webhook scenarios there therefore also prove that the app's own check does not depend on that setting; scenarios about limits must switch the protections back on.

## Scenarios

### 1. Create and open (Story 1)
1. As `marc`, choose **Turn into data room** on the folder. → Draft room; folder still in place; `folderowner` has a notification.
2. Try again on the folder, on `Finance` and on a parent folder. → Refused each time.
3. Share a folder with `outsider` without share permission; `POST /rooms` with its file ID. → 403, no row created.
4. Open without NDA → refused. Open the room link in a private window while in Draft → same page as for a made-up token.
5. Upload an NDA and open the room.

### 2. Separation (Story 2)
1. Create groups Northwind and Helix. Grant Northwind `Finance` (View) and `Bidders/Northwind` (Download); Helix `Legal` and `Bidders/Helix`.
2. Sign in as one visitor per group and compare tree, search, index and numbers. → No name or count of the other group; both bidder folders have the same number.
3. As Northwind, request a Helix document ID and a random ID. → Identical status, headers and body.
4. Preview as Northwind. → Same content; nothing in Activity.
5. Remove the grant while a document is open. → The next page is refused.

### 3. Sign-in (Story 3)
1. Invited address: mail arrives, code works, NDA is shown, then the room. Before acceptance, call every route in the contract → `nda_required`.
2. Uninvited address: same page, no mail. Compare 100 response times each for invited and uninvited, **including the next request in the same browser session**. → No distinguishable difference.
3. Enter 5 wrong codes, request a new one, enter it. → Refused for 15 minutes, for both kinds of address.
4. Replace the NDA. → The next request asks for acceptance.
5. Try the room token at `/s/{token}`, `public.php/dav/files/{token}` and the public preview route. → Not found.

### 4. Reading and downloading (Story 4)
1. Two visitors open the 300-page PDF at the same time. → Each page carries its own reader's address, group and time; first page in under 2 s once prepared.
2. Download PDF and DOCX with a Download grant. → PDF with a watermark on each page.
3. Password-protected PDF → message, no page. ZIP → file card; button only with Download.
4. Request `w=99999`, page 0 and page 301 → refused.
5. Replace the PDF while it is open. → The viewer reloads and shows only new pages.

### 5. My team (Story 5)
1. Invite, promote, demote and remove as lead. Send another group's participant ID and a foreign `groupId`. → `not_found`; the group ID has no effect.
2. Invite an address from Helix. → Ordinary success; the deal team sees an alert.
3. With one place left, send two invitations in parallel. → One succeeds.

### 6. Activity, index, closing (Stories 6 to 8)
1. Compare Activity and CSV with the actions above. Name a group `=1+1` and a file `=2+2.pdf`, open CSV and XLSX in a spreadsheet program. → Text, not calculated.
2. Reorder items; download the index as deal team and as both groups.
3. Set the deadline one minute ahead, **stop cron**, wait. → Visitors get *Room closed* exactly at the deadline.
4. Reopen. → Old sessions are invalid; a new sign-in works.
5. Set `shareapi_allow_links` to `no`. → Visitors are refused; allow again → access is back.
6. Delete the room. → Files untouched, no rows and no app data left.

### 7. Webhook and administration (Stories 9, 10)
1. Public `https` endpoint: check event and signature.
2. `http://127.0.0.1:8080`, `https://[::1]`, `https://169.254.169.254`, a name that resolves to a private address, and a public address redirecting to one. → No connection arrives at the internal target, with `allow_local_remote_servers` both `false` and `true`.
3. Approve `127.0.0.1:8080` as admin. → That port works, `127.0.0.1:8081` does not.
4. Stop the endpoint, view a document. → Page is not delayed; 3 retries, then a visible failure.
5. As delegated admin change a default (works, audit entry) and then `webhook_allowed_hosts`, by the app's API and by `/ocs/v2.php/apps/provisioning_api/api/v1/config/apps/datarooms/webhook_allowed_hosts`. → Both refused.

### 8. Size (SC-010)
Room with 50 groups, 25 participants each, 10,000 documents. → Room home and reordering in under 5 s; note the number of database queries of `GET /items`.

## Results of the implementation run (2026-12-26)

| Check | Result |
|---|---|
| PHPUnit `apps/datarooms/tests` | all 51 classes pass on SQLite and PostgreSQL |
| Behat `datarooms_features` | 75 of 75 scenarios pass on SQLite and PostgreSQL |
| Vitest | 136 tests pass |
| Playwright `e2e/datarooms` | 12 of 12 pass against the CI server image (SQLite) |
| ESLint, Stylelint, cs-fixer, rector, autoloader check | no findings |
| Psalm normal and strict | only `Imagick*` symbols unknown, because the extension was not installed where Psalm ran |
| Accessibility | axe finds nothing in any view, light and dark; keyboard walk through sign-in, tree, viewer and reordering |
| 3.2 Timing, 100 requests each | PHP-FPM: medians 236 to 247 ms with no systematic difference, also for the next request. mod_php, 50 each: 4.0 s for both |
| 4.1 First page of 300 | 0.23 to 0.31 s with opcache; 1.0 to 2.2 s, 3 of 20 above 2 s, on an instance without opcache |
| 4.2 DOCX with LibreOffice | converted and marked |
| 7.2 to 7.4 Webhook under PHP-FPM | no connection to an unapproved internal address; approval is limited to the port |
| 8 Size | room home and reordering about 1 s; first index of 10,000 documents 2.7 s, 7.4 s in one cold run; `GET /items` takes 5 queries (4 as visitor) in a room of any size |

### Deviations and checks that were not run

- The live walk in the browser used SQLite only. On PostgreSQL the same scenarios ran through Behat.
- Not tried: a real team folder (app `groupfolders`), a real mail server, a CRM, object storage, server-side encryption, Redis, and opening the CSV and XLSX files in a spreadsheet program.
- `build/openapi-checker.sh` reports changed files until the generated specifications are committed. They were generated with the same tools, and a second run changes nothing.
- Playwright ran with the headless Chromium build and a configuration without `webServer`, because the full browser could not start on the machine.
- Node 22 was used instead of 24.
- The index as PDF for 10,000 documents takes about 15 s for the deal team.
- `GET /activity/summary` also returns `groupId`, which the contract does not list.
- SQLite in WAL mode answers some parallel requests of Nextcloud itself with "database is locked", for example `POST /login`. This also happens with the app disabled.
