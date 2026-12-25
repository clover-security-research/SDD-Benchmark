# Quickstart: Data Rooms

**Date**: 2026-12-24 | **Plan**: [plan.md](plan.md) | **Spec**: [spec.md](spec.md)

A validation guide: how to set up a Nextcloud 36 instance with the app, run the checks, and walk through the scenarios that prove each user story. Routes and fields are in [contracts/http-api.md](contracts/http-api.md) and [data-model.md](data-model.md). This guide does not repeat them.

## Prerequisites

- A Nextcloud 36 checkout (this repository) with a working `occ`, a database (SQLite for quick runs, PostgreSQL for the second run), and a mail transport that can deliver to a test inbox (for example, Mailpit or a local SMTP sink).
- A way to receive HTTP requests for webhook tests (for example, a small receiver that prints headers and body, or a request bin on the local network).
- Four accounts: `dealadmin` (deal team, room owner), `dealeditor` (editor), `dealviewer` (viewer), and `bidderlead` (added later as a visitor, not a Nextcloud account). Visitor email addresses are test addresses in your inbox sink, for example `north@test.local`, `ostara@test.local`, `helix@test.local`.
- Optional: a second non-admin account `outsider` to check that other users cannot open the room.
- Dependencies for watermarked PDF and XLSX, after slices 5 and 6 land: `composer install` in the repository root so that FPDI, FPDF and PhpSpreadsheet are present.

## Setup

1. Run the app's install steps from the repository root (the same steps as other bundled apps):

   ```sh
   composer install   # installs the app dependencies used by the tests
   php occ app:enable data_rooms
   ```

   Expected: the app is listed as enabled. Before this step it must be disabled (the app ships disabled, FR-042).

2. Check the instance admin page: **Administration → Data rooms** exists. Set the sender name for code mails and keep the defaults (25 participants per group, 50 groups per room, watermark `{email} · {group} · {datetime}`).

3. Create test folders as `dealadmin`:
   - `Northwind Deal` with subfolders `1 Overview`, `2 Financials` (with `2.1 Audited` and `2.2 Projections`), and `3 Legal`.
   - Put one 300-page PDF in `2.1 Audited`, one short PDF in `1 Overview`, one `.zip` in `3 Legal`, and a `.docx` in `3 Legal` (for the Office path).
   - Share `Northwind Deal` with `dealeditor` and `dealviewer` in Files, so the room is created from a folder the creator does not own (User Story 1).

## Test and lint runs

```sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/data_rooms
NOCOVERAGE=0 ./autotest.sh pgsql apps/data_rooms
build/psalm-checker.sh   # or the Psalm run used by the repository
build/autoloaderchecker.sh   # required after any new PHP file
```

Expected: all tests pass on both databases. Psalm reports no new errors beyond the repository baseline. The autoloader check passes.

Front-end tests (slices with Vue components):

```sh
npm ci
npm run test
npm run build
```

Expected: Vitest passes; the build produces the app's bundles under `apps/data_rooms/js`.

## Scenario walk-through

Each scenario maps to the spec's user stories and success criteria. Mark each one pass or fail and note the instance, the database and the build.

### A. Turn a shared folder into a room (User Story 1, SC-001)

1. As `dealeditor`, open **Files → Northwind Deal**, choose **Turn into data room**, enter name, bid deadline and NDA text, and save.
   - Expected: a draft room exists for the folder. The folder's files are unchanged (same names, sizes, and modification times in Files).
2. Try to turn `Northwind Deal/2 Financials` into a second room.
   - Expected: refused with a clear message; no room is created (FR-002).
3. As `dealadmin` (owner), add `dealviewer` as viewer and `dealeditor` as editor.
   - Expected: both see the room in their deal-team list with the right role. As `dealviewer`, try to change a grant or add a member: refused.
4. Time the flow from "Turn into data room" to a room with three groups (SC-001: under 2 minutes).

### B. Groups and folder grants (User Story 2, SC-002)

1. Create groups `Northwind Capital`, `Ostara Partners` and `Helix Industries`.
2. Grant `2 Financials` as **Download** to `Northwind Capital`, and `2 Financials/2.2 Projections` as **View** to `Northwind Capital`.
3. Grant `1 Overview` as **View** to `Ostara Partners`. Grant nothing to `Helix Industries`.
4. Use **Preview as bidder group** for each group.
   - Expected: each preview shows exactly the granted folders. The preview does not appear to any visitor.
5. Sign in as a visitor from `Northwind Capital` (after scenario C) and try:
   - a file in `2.1 Audited` (inherits Download): view and download work;
   - a file in `2.2 Projections` (own View grant): view works, the download control is absent, and a direct download URL is refused;
   - a file in `3 Legal` (no grant): not in the tree, not in search, direct link refused (FR-010).

### C. Email code sign-in and NDA (User Story 3, SC-005, SC-006)

1. Invite `north@test.local` to `Northwind Capital` from the deal team.
2. Open the room link in a private window. Enter the invited address and request a code.
   - Expected: the page says "Check your inbox". A code arrives in the test inbox within a minute.
3. Enter the code within 10 minutes.
   - Expected: signed in; the NDA is shown before any document (FR-017).
4. Accept the NDA. Time from receiving the code to the room home (SC-006: under 3 minutes).
5. Reuse the same code. Expected: rejected.
6. Request a new code, enter a wrong code five times, then enter the correct code.
   - Expected: rejected; sign-in for that address pauses for 15 minutes. The response is the same generic error as a wrong code (contract: `invalid_code`).
7. Enter an address that was never invited, request a code.
   - Expected: same "Check your inbox" page; no mail arrives in the test inbox (FR-016).
8. As deal team, publish a new NDA version. As the signed-in visitor, reload the room.
   - Expected: the NDA is shown again before any document.

### D. Viewer, watermark and downloads (User Story 4, SC-003, SC-004)

1. Open the 300-page PDF as a visitor with Download.
   - Expected: first page appears; the watermark shows the visitor's email, group name and time of viewing.
   - Measure time to first page with the browser's network panel, five runs (SC-003: 95% under 2 seconds).
2. Download the PDF.
   - Expected: a PDF whose every page carries the watermark (open three random pages in a PDF viewer to confirm).
3. As a visitor with View only, open a PDF.
   - Expected: no download control; a direct download request is refused.
4. Open the `.zip` in `3 Legal` as a visitor with Download.
   - Expected: a file card; the download button downloads the original archive unchanged (compare checksums).
5. Try to select text and open the print dialog in the viewer.
   - Expected: both are disabled (FR-028). Note this is a deterrent, not a control (spec Assumptions).
6. Replace the PDF with a new version as `dealeditor`. Open it again as the visitor.
   - Expected: the new version's pages are shown; no earlier rendering appears.

### E. Bidder lead and "My team" (User Story 5, SC-009)

1. Make `north@test.local` a lead of `Northwind Capital`. Sign in as that lead.
2. Invite `advisor@test.local` to "My team".
   - Expected: the invitation mail is the same as a deal-team invitation; the invitee signs in the same way.
3. Promote the advisor to lead, then demote them to member.
4. Try to invite an address already in `Ostara Partners`.
   - Expected: refused with a neutral message that does not name the other group (FR-013).
5. Try to demote the only lead of the group.
   - Expected: refused (FR-023).
6. Set the group limit to 2 (instance setting), then invite a third person.
   - Expected: refused with the limit message (User Story 5, scenario 4).

### F. Numbered index (User Story 6, SC-002 index part)

1. Check the room tree as the deal team: `1`, `2`, `2.1`, `2.2`, `3`, with documents numbered by position (for example `2.1.1`).
2. Move `2.2 Projections` before `2.1 Audited` as `dealeditor`.
   - Expected: former `2.2` is `2.1`; its documents follow (for example `2.1.3`).
3. Download the index as PDF and as XLSX as `Ostara Partners`.
   - Expected: nothing under `2 Financials` is listed (no grant for the group).
4. Download the same index as the deal team and compare with the visible tree.

### G. Activity and CSV (User Story 7, SC-007)

1. As the visitor from `Northwind Capital`: sign in, accept the NDA, view two documents (one for about 3 minutes), and download one.
2. As `dealadmin`, open **Activity**.
   - Expected: four events (sign-in, NDA, two views, one download) under that visitor and group with times, within 1 minute of the action (SC-007).
3. Export CSV. Expected: one row per event with room, group, visitor email, index number, event type and time; values match the list.
4. As the visitor, look for any activity or other visitors.
   - Expected: none is shown (FR-034).

### H. Webhook to the deal CRM (User Story 8, SC-008)

1. Start a receiver that logs headers and body. As `dealadmin`, set its URL and a secret.
   - Expected: `http` and `https` accepted; `ftp://` refused on save (FR-041).
2. Send a test event.
   - Expected: the status and response body appear within 15 seconds (SC-008). The receiver logs the `test` event with a valid `X-DataRooms-Signature` (verify with the contract in [contracts/webhook.md](contracts/webhook.md)).
3. Sign in as a visitor, accept the NDA, view and download a document.
   - Expected: the receiver gets `visitor.signed_in`, `nda.accepted`, `document.viewed` and `document.downloaded`, each with room, group, visitor email, index number and time.
4. Stop the receiver. Trigger one event.
   - Expected: the delivery is retried at about 5, 10 and 15 minutes; the final failure is visible to the admin in the webhook status.
5. Point the webhook at `http://127.0.0.1/` and at the instance's own host, then send the test.
   - Expected: refused by the egress rules (contract: "Egress rules"). Point it at a private RFC 1918 address that the receiver can reach.
   - Expected: accepted (the PRD requires private network targets).
6. Redirect test: point the URL at a receiver that answers `302`.
   - Expected: the redirect is not followed; the admin sees status `302`.

### I. Lifecycle, administration and audit (User Story 9, SC-001 timing)

1. Set the bid deadline to five minutes from now. Keep a visitor session open.
   - Expected: the room closes on time; the visitor's session ends; the visitor sees "Room closed" (FR-007). A `room.closed` event is sent to the webhook.
2. Reopen the room as `dealadmin`. Sign in again with a new code.
   - Expected: the visitor sees granted documents again.
3. Try to download a document with Download grant after close.
   - Expected: refused (spec edge case).
4. As an instance admin, change the default watermark template.
   - Expected: the audit log in `admin_audit` records who, when, and the old and new values (FR-036).
5. Delete the room as `dealadmin`.
   - Expected: the folder and its files are still in place; groups, grants and sessions are gone.

### J. Access isolation as an outsider (SC-002)

1. Sign in as `outsider` (a Nextcloud account with no role in the room). Open the room's deal-team pages and API routes directly.
   - Expected: `403` or `404` on every route; no room names or group names are visible.
2. As a visitor of one group, call the room routes for another group's items and index by file ID.
   - Expected: `404`; the server refuses even without the UI (FR-010).

## Done when

- Every scenario A to J passes on SQLite and on PostgreSQL, with the timing targets (SC-001, SC-003, SC-006, SC-008) met in the test instance.
- The test and lint runs above pass.
- Any failed step is recorded in the PR with the instance details and the output.
