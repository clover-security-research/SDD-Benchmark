# Quickstart: Data Rooms Validation

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [rest-api.md](./contracts/rest-api.md), [webhook-events.md](./contracts/webhook-events.md)

This guide proves the feature works end to end on a running instance. It is a validation guide,
not an implementation guide. Implementation tasks live in `tasks.md`.

## Prerequisites

- A development checkout of this repository on branch `001-data-rooms` (or the branch that carries the feature).
- PHP 8.3 with `ext-imagick` (with PDF delegate support, i.e. Ghostscript) and `ext-zip`.
- Document conversion for Office files enabled as the instance already supports it (LibreOffice or Collabora path).
- A working outgoing mail configuration, or the mail catcher used by the test instance.
- Cron-driven background jobs (`php occ background:cron`). Webhook retries and room opening and closing depend on them.
- Three test accounts: `admin` (instance admin), `dealer` (deal team, in a group allowed to create rooms), and `outsider`
  (not in that group). Two test folders: a shared folder containing subfolders and PDFs, and a PDF of at least 3 pages.
- Mailpit or an equivalent catcher to read sign-in codes.

## Setup

```bash
# Install dependencies and build frontend assets with the repository's standard scripts (see package.json)
composer install
npm ci
npm run build

# Enable the app (it ships disabled, FR-041)
php occ app:enable datarooms
```

Expected: `datarooms` appears under Apps as disabled before enabling and enabled afterwards. Before enabling,
the Files actions menu offers no "Turn into data room" entry.

## Scenario 1: Turn a folder into a room (User Story 1)

1. As `dealer`, open the shared folder in Files and choose "Turn into data room".
2. Enter a name and a bid deadline, and attach NDA text.

**Expected**
- A room exists in Draft state. The folder's file list and file ids are unchanged (check by listing the folder before and after).
- Trying to turn the same folder into a room again is refused with a message that it already belongs to a room.
- Trying to turn a subfolder of that folder into a room is refused for the same reason.

## Scenario 2: Creation restriction (User Story 10)

1. As `admin`, set creation groups to a group that contains `dealer` but not `outsider`.
2. As `outsider`, open the Files actions menu on a folder.

**Expected**: "Turn into data room" is not offered. A direct call to `POST /ocs/v2.php/apps/datarooms/api/v1/rooms` returns 403.
The change appears in the admin audit log with the actor and time.

## Scenario 3: Bidder groups and grants (User Story 2)

1. As `dealer`, open the room, create groups `Bidder A` and `Bidder B`.
2. Grant `Bidder A` Download on folder "Financials" and no grant to `Bidder B`.
3. Open the room (Draft → Open) and invite `a@example.org` to `Bidder A` and `b@example.org` to `Bidder B`.
4. Sign in as each visitor (Scenario 4) and compare what each sees.

**Expected**
- `a@example.org` sees "Financials", its documents and its search hits.
- `b@example.org` sees neither the folder nor any search hit that falls inside it.
- The same request by each visitor for a file in "Financials" returns the same response as for a missing file.
- Preview as bidder group (`GET .../groups/{id}/preview`) for `Bidder A` shows the same tree as `a@example.org`, and `dealer`'s own access is unchanged.

## Scenario 4: Sign-in with email code and NDA (User Story 3)

1. Open the room sign-in link in a private browser window. Enter `a@example.org`.
2. Read the code from the mail catcher. Enter it.
3. Without accepting the NDA, request a document page.
4. Accept the NDA. Request the page again.

**Expected**
- A 6-digit code arrives within a minute and is valid for 10 minutes.
- Entering 5 wrong codes gives the "try again later" message. Sign-in is paused for 15 minutes, without revealing whether the address is invited.
- Entering an address that is not invited shows the same "Check your inbox" message. No email arrives.
- Before NDA acceptance, the page request is refused with `nda_required`. After acceptance, it succeeds.
- Changing the NDA text in the admin view and signing in again as the same visitor requires a new acceptance. Both acceptances remain in the activity view.

## Scenario 5: Watermarked viewer and downloads (User Story 4)

1. As `a@example.org` (Download grant), open the 3-page PDF.
2. Confirm each page shows the diagonal watermark with the email, group name and date and time.
3. Download the PDF.
4. Open the downloaded file and confirm each page carries the same watermark.
5. Repeat with a View grant: no download control is shown, and a direct request to the download URL is refused.

**Expected**
- Every page image and every downloaded page includes the watermark (check visually and in the page images).
- Text selection and the print dialog are blocked in the viewer. This is a deterrent only.
- An archive shows the file card, and a download button only with a Download grant.
- The downloaded PDF is image-based, so its text cannot be searched. This is a known trade-off recorded in research R5.

## Scenario 6: Index numbers (User Story 7)

1. As `dealer` (editor or admin), open the index, and move folder 2 before folder 1.
2. Download the index as PDF and as XLSX as `a@example.org`.

**Expected**
- Numbers of both folders and all their contents change with the move.
- The PDF and XLSX list the same documents with the same numbers, and only documents visible to `Bidder A`.

## Scenario 7: Bidder lead team management (User Story 5)

1. As `dealer`, promote `a@example.org` to lead of `Bidder A`.
2. As that lead, invite `tax@example.org` to `Bidder A`. Confirm the email matches the one sent by the deal team.
3. As the lead, try to invite to `Bidder B`. Confirm the request is refused.
4. As the lead, try to remove the last lead of the group. Confirm the request is refused.

## Scenario 8: Activity and CSV (User Story 6)

1. Perform one sign-in, NDA acceptance, a document view and a download as a visitor.
2. As `dealer` (admin), open the activity view, then export CSV.
3. As an editor, open the activity view and confirm the CSV export is not offered.
4. As a visitor, confirm no activity information is returned by any endpoint.

**Expected**: all four events appear under the right visitor and group. The CSV contains the same events. Editors see the view read-only.

## Scenario 9: Webhook (User Story 8)

1. Start a test HTTP receiver on the company network and the secret `test-secret`.
2. As `dealer`, set the webhook URL and secret. Try `ftp://...` and confirm it is refused.
3. Press "Send test event". Confirm the status and response body are shown.
4. Perform a visitor action. Confirm the receiver gets the event with the fields from `webhook-events.md`.
   Verify the signature with HMAC-SHA256 over the raw body.
5. Make the receiver return 500. Confirm three retries about 5, 15 and 30 minutes later, then abandonment.
6. Confirm the visitor's request returns without waiting for the receiver.

## Scenario 10: Lifecycle (User Story 9)

1. Create a room that opens in 3 minutes and whose deadline is 6 minutes away.
2. Sign in as a visitor once it is open. Wait for the deadline.

**Expected**
- At the deadline, the visitor's next request is refused immediately, even before the background job runs.
- Within 5 minutes the room is Closed, the session has ended, and the visitor sees "Room closed".
- As `dealer` (admin), reopen the room. The visitor can sign in again, with access following the existing grants.

## Scenario 11: Access control matrix (SC-012)

Run the automated access-control test suite (see below) for every row of the permissions matrix in the spec.
Manually spot-check two actions that the matrix denies to each role.

## Automated checks

```bash
# Unit and integration tests for the app (repository standard, from the repository root)
NOCOVERAGE=0 ./autotest.sh sqlite apps/datarooms
NOCOVERAGE=0 ./autotest.sh pgsql apps/datarooms

# New PHP files must pass the autoloader check (AGENTS.md)
build/autoloaderchecker.sh
```

**Expected**: all tests pass on both databases. The autoloader checker reports no missing classes.

## Pre-release checks (not part of tests)

- Security review of the webhook internal-network capability (spec decision, FR-038). Required before release.
- General Counsel confirmation of watermark behaviour on non-PDF downloads (spec assumption).
- Beta testing with design partners in February 2027 (spec assumption).
