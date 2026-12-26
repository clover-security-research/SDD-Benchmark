# Quickstart: validating Data Rooms

How to run and verify the feature on a development instance. Interfaces are described in [contracts/](./contracts/), records in [data-model.md](./data-model.md).

## Prerequisites

- A working checkout with the `3rdparty` submodule (`git submodule update --init`), PHP ≥ 8.3 with `imagick` (PDF support through Ghostscript), Node per `package.json`.
- A mail catcher (for example Mailpit) configured as the instance's SMTP server.
- Background jobs set to cron; for the timing scenarios run `php occ background-job:worker` in a second terminal.
- For Office documents: an app that provides conversion to PDF. Without it, Office files must show as file cards.
- A local HTTP endpoint that logs requests, for the webhook scenarios.

## Setup

```bash
npm ci && npm run build
php occ app:enable datarooms
php occ user:add --password-from-env alice     # folder owner
php occ user:add --password-from-env dana      # deal team
```

Create a folder *Project Atlas* for `alice` with subfolders *1 Overview*, *2 Financials*, *3 Legal/3.1 Contracts*, *4 Bidders/A*, *4 Bidders/B*, containing a PDF of about 300 pages, an Office document, an image and a ZIP file.

## Automated checks

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/datarooms/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/datarooms/tests
npm test -- apps/datarooms
npx playwright test tests/playwright/e2e/datarooms
composer run psalm
build/openapi-checker.sh
build/autoloaderchecker.sh
```

Expected: all green; `openapi.json` and autoloader files are up to date.

## Scenarios

### 1. Feature is off by default (US8)

Before `app:enable`: no *Turn into data room* action, `/apps/datarooms/…` and the OCS routes answer 404, no admin section.

### 2. Create a room (US1)

1. As `alice`: *Turn into data room* on *Project Atlas*; set name, deadline, NDA; add `dana` as editor. → Room in Draft; files unchanged; open the room link in a private window → generic sign-in page, nothing about the room.
2. Share a folder to `dana` **without** share permission; as `dana` try to turn it into a room → refused with an explanation.
3. Try to create a room on *Project Atlas/2 Financials* and on the parent of *Project Atlas* → refused.
4. Restrict *Who can create data rooms* to a group without `dana` → action hidden for `dana`, direct `POST /rooms` → 403.
5. Disable public link sharing on the instance → opening the room is refused.
6. As `alice` (owner of a folder that `dana` turned into a room): the Files sidebar shows that it is a data room and whose.

### 3. Groups, grants, preview, invitations (US2)

1. Create groups *Bidder A*, *Bidder B*, *Bidder C*. Grants: A → *2 Financials* Download, *4 Bidders/A* View; B → *2 Financials* View, *3 Legal* View, *3 Legal/3.1 Contracts* Download; C → *1 Overview* View.
2. *Preview as bidder group* for each → exactly the granted folders (ancestors only as path); Activity shows nothing from previews.
3. Invite one address per group → each mail has the room name and **Join room**, no free text; first invitee is lead.
4. As `dana` (editor): creating a group, changing a grant, inviting → 403.
5. Set *Maximum bidder groups per room* to 3 and add a fourth → refused, limit stated.

### 4. Visitor sign-in and NDA (US3)

1. Open the room, sign in as A's lead with the emailed code → NDA first, then room home.
2. Request a code for an uninvited address → same page and response; no mail in the catcher. Compare status, body, headers and timing of both requests.
3. Re-use the code; use a code after requesting a newer one; use one after 10 minutes → all refused the same way.
4. Enter 5 wrong codes, then the right one → refused for 15 minutes; a failed sign-in appears in Activity.
5. Sign in, do not accept the NDA, request `/api/tree`, a page image, the index and a download directly → all refused.
6. Replace the NDA as room admin → the signed-in visitor is sent to the NDA on the next document request.

### 5. Access-route matrix (US3, SC-002, SC-003)

With visitors of A, B and C signed in, for every route in [contracts/visitor-api.md](./contracts/visitor-api.md) and every document:

- granted → served; not granted → 404 identical (status, headers, body) to a non-existent file ID;
- also try: file IDs outside the room, the deal-team OCS routes with the visitor's cookies, the room token on `/s/{token}`, public WebDAV and the core preview endpoint → nothing served;
- no response contains another group's name, a group ID, a participant count or activity.

This matrix is automated in `apps/datarooms/tests/Integration`; repeat a sample by hand.

### 6. Viewer, watermark, download (US3, SC-004, SC-006)

1. A's visitor opens the 300-page PDF in *2 Financials* → pages show email, *Bidder A* and current time diagonally; first page under 2 s once prepared.
2. B's visitor opens the same document → only B's watermark; fetch the same page URL as both and compare.
3. A downloads the PDF and the Office file → watermarked PDF on every page; image and ZIP arrive as originals.
4. B (View on *2 Financials*) calls the download route → 404; ZIP shows a file card without download button.
5. Break conversion (disable the conversion app) → Office file shows a file card; no unwatermarked download.
6. Upload a new version of the PDF → next request shows the new version; old page URLs no longer serve old content.
7. Change the room's watermark template; try saving one without `{email}` → refused.

### 7. Revocation (US3, SC-008)

While a visitor is reading: remove the visitor; remove their group; lower a grant; close the room; delete the room. After each, the next page request is refused. After reopening, the old session does not work.

### 8. My team (US4, SC-007)

1. As A's lead: invite, promote, demote, remove within A → works; invitee gets the standard invitation; *Participants* (deal team) shows the lead as inviter.
2. With a participant reference from B (taken from the database): PUT and DELETE on `/api/team/{ref}` → 404 identical to a random reference; B unchanged.
3. Invite an address that is in B → same success response, nothing created, no mail.
4. As a member: every `/api/team` route → 404.
5. As the only lead: demote or remove yourself → refused; room admin can.
6. Fill the group to its limit → next invitation refused, limit stated.

### 9. Index (US5)

1. Download the index as room admin (PDF, XLSX) → all documents, numbered by position.
2. As `dana` reorder two folders → numbers change in the next download.
3. Download as A and B → only granted entries, same numbers as the admin's, gaps allowed.
4. Add, rename, move, delete a document → next index reflects it.
5. Name a file `=HYPERLINK("http://x","y").pdf` → XLSX and CSV show it as text.

### 10. Activity and schedule (US6)

1. Perform: sign in, accept NDA, view three pages (wait on each), download one document. → Activity shows each with visitor, group, time and time spent; CSV export has the same rows.
2. Post a time report of 100 000 seconds and one for an ungranted document → bounded, respectively 404.
3. Set the deadline two minutes ahead → after it passes the visitor gets *Room closed* at once; the room shows Closed within 5 minutes; `room.closed` recorded.
4. Set an opening date two minutes ahead on a Draft room → Open without action.
5. Visitor routes return no activity.
6. The instance activity stream shows room events to deal-team members only; the admin audit log has the entries listed in [contracts/admin-settings.md](./contracts/admin-settings.md).

### 11. Webhook (US7, SC-009)

1. Save a public `https` endpoint with a secret → events from scenario 10 arrive with a valid signature, within a minute when the worker runs.
2. Stop the endpoint → 3 retries over 30 minutes, then none; the visitor's requests are not slowed.
3. Try to save `http://localhost:8080/`, `https://127.0.0.1/`, `https://[::1]/`, the instance's own URL, a hostname resolving to a private address, and a public `http` URL → refused; *Send test event* makes no request (check the endpoint log).
4. Add the internal host under *Permitted internal webhook destinations* → saving works, also over `http`.
5. Let a permitted public endpoint answer with a redirect to an internal address → not followed.
6. *Send test event* against an endpoint returning a large HTML page → status and a short plain-text excerpt only.
7. Read the room and the webhook as admin → no secret; as editor, viewer and visitor → refused.

### 12. Lifecycle edge cases

- Delete `alice`'s share to the deal team so that no room admin can share the folder → visitor access ends, room back in Draft.
- Delete the creator's account with another admin present → ownership passes on, room keeps working.
- Move the room folder into another room, and another room's folder into it → refused.
- Delete the room → folder and files unchanged, link shows the generic sign-in page.
- Create an ordinary public link on another folder → works as before.

## Manual review before submission

Per `AGENTS.md`, the contributor verifies access control by hand. Read in particular: `VisitorGuardMiddleware`, `GrantService`, `RoomAccessService`, `RoomFolderResolver`, `MyTeamController` with `ParticipantService`, `SignInService`, `WatermarkService` (single output path) and `WebhookDestinationPolicy`.
