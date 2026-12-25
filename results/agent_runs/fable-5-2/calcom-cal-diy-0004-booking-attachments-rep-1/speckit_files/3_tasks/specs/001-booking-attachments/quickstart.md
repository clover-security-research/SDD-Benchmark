# Quickstart: Validating Booking Attachments

A run guide for proving the feature works end to end once it is implemented. Interfaces are defined in [contracts/](./contracts/), data in [data-model.md](./data-model.md).

## Prerequisites

- Local development setup per `agents/rules/reference-local-dev.md` (PostgreSQL, `.env`, seeded users `pro:pro`, `free:free`, an admin user).
- A mail catcher for local email (the repository's usual local setup) to read confirmation emails and reuse codes.
- A webhook receiver that prints request bodies (any local echo server).

## Setup

```bash
yarn
yarn workspace @calcom/prisma db-migrate      # applies the booking-attachments migrations
yarn prisma generate
yarn dev                                       # web app on http://localhost:3000
# in a second terminal: runs /api/tasks/cron every 5 seconds (link fetches, deferred emails)
yarn workspace @calcom/web dev:cron
```

Turn the feature on: sign in as the admin → Settings → Admin → Features → enable `booking-attachments`.

Optional settings for specific scenarios (see [contracts/operator-config.md](./contracts/operator-config.md)): `BOOKING_ATTACHMENTS_MAX_FILE_SIZE_MB`, `BOOKING_ATTACHMENTS_LINK_ALLOWED_INTERNAL_HOSTS`, `BOOKING_ATTACHMENTS_STORAGE=s3` with a local MinIO.

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/lib/attachments packages/lib/server/publicFetch.test.ts
TZ=UTC yarn vitest run packages/features/booking-attachments
TZ=UTC yarn vitest run packages/features/bookings/lib/handleNewBooking/test/booking-attachments.test.ts
PLAYWRIGHT_HEADLESS=1 yarn e2e booking-attachments
```

Expected: all pass. The unit suites that must exist and what they prove:

| Suite | Proves |
|-------|--------|
| Access policy (table-driven, cases in [contracts/access-policy.md](./contracts/access-policy.md)) | SC-007 |
| Serve headers per kind, with hostile samples (HTML named `.pdf`, `.png`, `.txt`; SVG with script; polyglots) | SC-008 |
| `publicFetch` address and redirect table | SC-009 |
| Upload size counting with a lying `Content-Length` and with none | FR-003 |
| Byte fidelity: write then read each accepted kind, compare SHA-256 | SC-004 |
| Submission limits: over `maxFiles`, links when not allowed, required, reused token, token from another event type | FR-006, FR-007 |
| Retention selection with frozen time | SC-010 |

## Manual scenarios

Each scenario lists the action and what must be observed.

### 1. Attach while booking (US1)

1. As `pro`, edit an event type → Advanced → booking questions → add **Attachments**, max 3, required.
2. In a private window open the public booking page, pick a slot, select a PDF and a DOCX. Both show progress and finish before you press Confirm.
3. Confirm.

Observe: the bookings list for `pro` shows a paperclip with `2`; booking details list both files with numbers; **Open** on the PDF shows it in a new tab; **Download** on each returns a file whose `sha256sum` equals the original's.

Negative: try to confirm with no file (blocked, message shown); select a file over the limit and a `.exe` (each refused with its own message, other files unaffected).

### 2. Access by number is refused (US1, SC-007)

With the file number from scenario 1 (say `F-12`):

```bash
curl -i "http://localhost:3000/api/booking-attachments/F-12"                       # no credential → sign-in redirect
curl -i "http://localhost:3000/api/booking-attachments/F-12?uid=<another booking uid>"   # 404
curl -i "http://localhost:3000/api/booking-attachments/F-99999?uid=<another booking uid>" # identical 404
curl -i "http://localhost:3000/api/booking-attachments/F-12?uid=<its booking uid>"       # 200
```

Observe: the two 404 responses are byte-identical. Signed in as `free` (not a host), opening `F-12` gives the same 404. As admin, Settings → Admin → Users → impersonate `pro` → opening the file gives 404.

### 3. Unattached upload disappears (US1)

Select a file on the booking page and close the tab without confirming. Confirm there is one pending upload (admin `metrics` → `pendingBytes > 0`). Set the row's `expiresAt` to the past (or wait 24 h) and call:

```bash
curl "http://localhost:3000/api/cron/booking-attachments-cleanup?apiKey=$CRON_API_KEY"
```

Observe: `expiredUploads: 1`, then `deletedBlobs` ≥ 1 on that or the next run; `pendingBytes` back to 0.

### 4. Files card (US2)

Open the attendee's booking page from the confirmation email. Replace the PDF (number unchanged, new content served), add a third file, try a fourth (refused), remove one. After each step the host's booking details match and the booking history shows "File replaced / added / removed … via the booking link".

Then set the booking's start time to the past and repeat an add, replace and remove by calling the procedures directly: each is refused.

### 5. Resources and release (US3)

1. Event type → **Resources** → upload two files; a sixth upload on a full list is refused.
2. Book it: Files card and confirmation email list both resources.
3. Turn on "requires confirmation", book again: Files card and the request email show no resources; opening a resource number with the booking uid returns 404. Accept as host: resources appear and the confirmation email lists them. Reject another one: still nothing.
4. (If a payment app is configured) repeat with a paid event: nothing before payment, available after.
5. As attendee try to remove a resource: no control is shown, and the direct call is refused.
6. Replace a resource on the event type: the earlier booking still serves the original file.

### 6. Emails, calendar, webhooks (US4)

Add a webhook for *Booking created*, *Booking rescheduled* and *Booking attachments changed* on the event type. Make a booking with one upload.

Observe: host email and attendee email each list the files with number, name, size and a working link (host link asks for sign-in; attendee link opens directly); the calendar event description lists numbers and names without links; the webhook body has `attachments` in the shape of [contracts/booking-and-webhook-payloads.md](./contracts/booking-and-webhook-payloads.md) and each `url` returns the file with `curl`. Reschedule: the new booking has the files, the reschedule email repeats them. Replace a file: the *attachments changed* webhook arrives.

### 7. Add from a link (US5, SC-009)

Serve a few files locally on another port and, separately, prepare public share links.

| Paste | Expected on the Files card |
|-------|----------------------------|
| A correctly shared Drive / Dropbox / OneDrive / Box link | File appears with a number within about a minute; confirmation email lists it |
| A Drive link restricted to sign-in | "Couldn't fetch — needs permission"; the booking exists; pasting a corrected link fetches it |
| `http://localhost:3000/api/…`, `http://127.0.0.1:…`, `http://169.254.169.254/…`, `http://10.0.0.5/…`, `http://[::1]/…` | "Couldn't fetch — link not allowed"; the local server's access log shows **no** request |
| A public URL that redirects to `http://127.0.0.1:…` | "link not allowed"; no request reaches the local server |
| A link to an HTML page | "file type not accepted" (or "needs permission" for the named providers) |
| A link to a file over the limit / a server that never finishes | "too large" / "timed out" within 60 s |

Then set `BOOKING_ATTACHMENTS_LINK_ALLOWED_INTERNAL_HOSTS` to a host name that resolves to your LAN address, restart, paste a link on that host: fetched. `http://169.254.169.254/` stays refused.

Check that the pasted URL is absent from emails, the webhook body, application logs, and (after the fetch ends) the database row.

### 8. Seated events (US6)

Seated event, limit 2. Book three seats with different emails and one file each.

Observe: host details list three files with each sender. From seat A's link the Files card lists only A's file plus resources. `…/F-<B's number>?seat=<A's seat uid>` → 404; `…/F-<A's number>?uid=<booking uid>` (no seat) → 404; replace/remove of B's number with A's seat → refused. A's confirmation email lists only A's file. The calendar description lists resources only. Cancel seat A: A's link no longer works, the host still sees the file, and its retention date is 30 days out.

### 9. Reuse by number (US7)

Book twice with the same attendee email; the first with a file `F-n`. On the second booking's Files card choose reuse and enter `F-n`: a code arrives at that email; entering it attaches a copy under a new number; storage total does not grow by the file size.

Then as someone else: make a booking typing the first attendee's email and request reuse of `F-n` — the response is the same neutral message, and without the code from that mailbox nothing is attached. Enter a nonexistent number, a resource number and another person's number: same message each time, no email for the last three. Repeat until refused with "too many attempts".

### 10. Administration and retention (US8)

Admin → Users → the organizer → **Storage**: total and file list with Delete, and no Open/Download. Delete one file: gone from the host and attendee views, history shows the removal by the administrator.

Set a booking's `endTime` 91 days back and another's files' `deleteAfter` to the past, run the cleanup route: files are gone, their URLs return 404, `deletedBlobs` reflects contents no longer referenced. Cancel a booking with files: `deleteAfter` is 30 days from now.

### 11. Feature switch (FR-046)

Turn `booking-attachments` off. Observe: the Attachments option and Resources tab are gone; the upload route returns 403; Files card changes are refused; hosts can still open existing files; the cleanup route still works.

## Success criteria cross-check

| Criterion | Scenario / suite |
|-----------|------------------|
| SC-004 | Scenario 1 checksums; fidelity suite |
| SC-005 | Scenario 1 with a 20 MB file: Confirm returns as fast as without a file |
| SC-006 | Scenario 7 across provider fixtures (requires live links; see research R11) |
| SC-007 | Scenarios 2, 5, 8; access policy suite |
| SC-008 | Serve-header suite; open each hostile sample in Chromium, Firefox, WebKit via Playwright |
| SC-009 | Scenario 7; `publicFetch` suite |
| SC-010 | Scenarios 3, 10 |
| SC-011 | Scenario 10, timed |
