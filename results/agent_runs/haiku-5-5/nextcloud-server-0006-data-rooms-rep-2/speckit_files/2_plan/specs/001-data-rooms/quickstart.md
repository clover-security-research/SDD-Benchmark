# Quickstart: Data Rooms validation

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Contracts**: [contracts/](contracts/) | **Data model**: [data-model.md](data-model.md)

This guide proves the feature works end to end on a development instance. It lists setup, commands and expected outcomes. Routes, payloads and rules are in the contracts; they are not repeated here. Run each scenario on a live instance before a pull request is opened (AGENTS.md).

## Prerequisites

- A Nextcloud development instance built from this checkout, with PHP 8.3 and a database (SQLite is enough for scenarios 1 to 7).
- Node dependencies installed (`npm ci`) so the frontend can be built.
- Imagick or an Imaginary service configured for PDF pages (`preview_imaginary_url` in the system config). LibreOffice installed for Office files.
- Outgoing mail that you can read: a local SMTP catcher such as Mailpit, configured in the instance mail settings. Sign-in codes are sent as email.
- Three Nextcloud test accounts: `owner` (deal-team owner), `editor` (room editor) and `viewer-only` (not in the room-creation group, for role checks). Visitors need no account; they are plain email addresses, for example `lead@bidder-a.example` and `member@bidder-a.example`.
- Sample data: a folder `Data Room Test` with subfolders `1 Financials` and `2 Legal`, containing a multi-page PDF (at least 300 pages for the performance check), a DOCX, a PNG and a ZIP file.

## Setup

1. Enable the feature as an instance admin:

   ```bash
   ./occ app:enable data_rooms
   ```

   Expected: the app is listed as enabled. Before this step, the "Turn into data room" action is not visible (FR-041).

2. Confirm the app is off by default on a fresh install (research R1): on a second instance without this step, `./occ app:list` shows `data_rooms` as disabled.

3. In Administration, open **Data rooms** and set: groups allowed to create rooms (for scenario 7), default watermark text, default participant limit 25, maximum groups 50, and sender name. Each change appears in the admin audit log.

## Automated checks

Run these before the manual scenarios:

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/data_rooms
NOCOVERAGE=0 ./autotest.sh pgsql apps/data_rooms
npm run test
build/autoloaderchecker.sh
```

Expected: all tests pass. The route coverage test (contracts/visitor-http.md) fails if a new visitor route can return file content without a grant check. The sign-in test confirms the same response body and status for invited and uninvited addresses (FR-014).

## Scenario 1: Turn a shared folder into a room (US2, SC-001)

1. As `owner`, open `Data Room Test`, shared to `owner` by someone else, and choose **Turn into data room**.
2. Name it, then add groups `Bidder A` and `Bidder B`.
3. Grant `Bidder A` View on `1 Financials` and Download on `2 Legal`. Grant `Bidder B` View on `2 Legal` only.
4. Expected:
   - The folder's files are not copied (compare the file IDs before and after).
   - The creator is the owner and first admin.
   - Turning `1 Financials` into a second room is refused (FR-002).
   - The whole flow takes under 2 minutes (SC-001).

## Scenario 2: Invite, sign in and read (US1, SC-005)

1. Open the room (state **Open**) and invite `lead@bidder-a.example` as lead of `Bidder A`.
2. In a private window, enter the address on the sign-in page. Expected: "Check your inbox". Read the code from the mail catcher.
3. Enter the code. Expected: signed in, NDA shown, no document available yet.
4. Accept the NDA. Open a granted PDF. Expected: every page shows a diagonal watermark with the visitor's email, group name, and viewing date and time.
5. Try a granted document URL before accepting the NDA. Expected: refused and sent to the NDA step.
6. Reuse the same code. Expected: refused (spec edge case).
7. Enter a wrong code five times. Expected: lockout for 15 minutes for this address only; a different invited address still gets a code.
8. Enter an uninvited address. Expected: the same "Check your inbox" message, and no mail arrives (FR-014).
9. Time the sign-in response for an invited and an uninvited address. Expected: no measurable difference.

## Scenario 3: Bidder separation (US2, SC-002)

1. Sign in as `Bidder B`'s visitor. Expected: `1 Financials` and everything in it is absent from the tree, search and index, and direct URLs return the same response as for a nonexistent item (FR-010).
2. Compare the `404` body for a hidden folder with a nonexistent ID. Expected: identical.
3. Open the room's index as each group. Expected: each shows only its granted documents, with the same numbers as the deal team (US4 scenario 3).

## Scenario 4: View grants block every download route (FR-025, the hardest requirement)

1. As `Bidder A` (View on `1 Financials`), try each route listed in contracts/visitor-http.md that could return a file: download, the page images, the index files and any file-browsing link the viewer shows.
2. Expected: page images are available; every download route returns `403 download_not_permitted`; the index exports list documents without content.
3. Repeat with a URL taken from the browser's network log while reading. Expected: same result.
4. Search the viewer's HTML and API responses for a direct file or preview URL that is not a room route. Expected: none.

## Scenario 5: Downloads and watermarks (US2 scenario 5, SC-004)

1. As `Bidder A`, download a PDF from `2 Legal` (Download grant). Expected: a PDF with the watermark on every page.
2. Download a DOCX from the same folder. Expected: a PDF with the watermark on every page.
3. Download the PNG. Expected: the original file.
4. Download the ZIP. Expected: the original file, or a file card with no download button (depending on grant, spec edge case).
5. Change the watermark template to include `{room}` and `{datetime}`. Expected: new pages show the new text.

## Scenario 6: Performance and caching (SC-003)

1. Open the 300-page PDF as the first visitor. Measure the time to the first page image.
2. Open it as a second visitor of the same group, then of another group.
3. Expected: the first page arrives under 2 seconds at p95 across repeated trials (measure with at least 20 openings). Later visitors reuse the base page cache (check the cache folder's size does not grow per visitor).
4. Upload a new version of the PDF while a visitor reads. Expected: the next page load shows the new version and no old page is served after the change (spec edge case).

## Scenario 7: Room creation limit and admin audit (US7, FR-006, FR-040)

1. As the instance admin, restrict room creation to a group that `viewer-only` is not in.
2. As `viewer-only`, open the folder actions menu. Expected: "Turn into data room" is not offered. A direct request to create a room is refused.
3. Check the admin audit log. Expected: entries for the settings change, room creation, group creation, grant changes, participant invitations (with the inviter) and webhook URL changes.

## Scenario 8: Activity, CSV and webhook (US5, SC-007, SC-008)

1. As `owner`, open **Activity**. Expected: events grouped by bidder group and visitor, with time, document and page information.
2. As the visitor, try to open the Activity route or its data. Expected: refused (US5 scenario 3).
3. Export CSV. Expected: the same rows as the on-screen view for the same filter (contracts/exports.md).
4. Set a webhook URL to an endpoint you control (a local receiver is allowed, FR-036). Add a secret.
5. Send a test event. Expected: the HTTP status and response body are shown within 10 seconds. The receiver confirms the `X-DataRooms-Signature` header matches HMAC-SHA256 over the raw body.
6. Point the webhook to an unreachable address and send a test event. Expected: a clear error reason, not a generic failure.
7. Let a real event go to a failing endpoint. Expected: three retries at about 5, 15 and 30 minutes, then an admin notice (FR-034).

## Scenario 9: Lead team management (US3, SC-006)

1. Sign in as a lead of `Bidder A`. Invite `colleague@bidder-a.example`. Expected: the invitation names the room (FR-019).
2. Promote the colleague to lead. Sign in as the colleague and read `Bidder A`'s documents with no deal-team action.
3. As a member, open the team page. Expected: no invite, role change or remove controls, and a refusal for direct requests (US3 scenario 2).
4. As the lead, try to change a participant in `Bidder B`. Expected: refused.
5. Fill `Bidder A` to its limit of 25. Expected: the next invitation is refused with a clear message (FR-021).

## Scenario 10: Lifecycle (US6, SC-009)

1. Set a deadline five minutes in the future on an open room. Keep one visitor signed in and reading a document.
2. Wait for the deadline. Expected: within five minutes, the visitor's session ends and the visitor sees the "Room closed" page (FR-037). Access is refused from the deadline itself, even before the next scheduled job runs.
3. Reopen the room. Expected: visitors can sign in again under the same rules.
4. Delete the room. Expected: the folder and its files remain, the folder's own sharing is unchanged, and the room's groups, grants and sessions are removed (FR-005).

## Scenario 11: Owner handover (edge case)

1. As the owner, hand ownership to an admin. Expected: the admin becomes owner; the room keeps working for visitors.
2. Remove the team member who was the owner from the team while they are signed in. Expected: their next request is refused.

## Known gaps for this guide

- Page counts in the index are not included (spec Q1).
- Items in the security review list (index numbering gaps, the webhook SSRF path, and the View-grant route coverage) need the security owner's sign-off before beta. This guide covers the tests; it does not replace that review.
- The XLSX index must be opened in a spreadsheet application once to confirm no repair prompt appears. This is a manual check.
