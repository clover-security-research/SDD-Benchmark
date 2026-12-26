# Quickstart: validating Booking Attachments

A run guide for proving the feature works end to end. Interfaces are described in [contracts/](./contracts/), data in [data-model.md](./data-model.md), and the reasoning behind each behaviour in [research.md](./research.md).

## Prerequisites

- Local setup per `agents/rules/reference-local-dev.md` (`yarn`, `.env`, Postgres, `yarn workspace @calcom/prisma db-migrate`).
- Seeded users `pro:pro` (host) and `free:free` (unrelated user); an instance administrator account.
- A second browser profile or private window to act as attendees.

## Setup

```bash
yarn prisma generate
yarn workspace @calcom/prisma db-migrate     # applies the attachment tables and the feature seed
yarn dev
```

Enable the feature: sign in as the administrator → Settings → Admin → Features → turn on `booking-attachments`.

Optional settings for specific scenarios (see [contracts/configuration.md](./contracts/configuration.md)):

```bash
BOOKING_ATTACHMENTS_MAX_FILE_SIZE_MB=1          # makes the size limit easy to hit
BOOKING_ATTACHMENTS_LINK_ALLOWED_HOSTS=files.internal.test
CRON_API_KEY=local-cron-key
```

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/booking-attachments
TZ=UTC yarn vitest run packages/lib/server/fetchPublicFile.test.ts
TZ=UTC yarn vitest run packages/features/bookings/lib/handleNewBooking/test/booking-attachments.test.ts
PLAYWRIGHT_HEADLESS=1 yarn e2e booking-attachments        # ask before running full E2E suites
```

Expected: all pass. The unit suites to look for:

| Suite | Proves |
|---|---|
| Access matrix (`BookingAttachmentAccessService`) | SC-008: every credential × booking state × file kind combination, including other booking, other seat, bare `uid` on a seated booking, unreleased resource, impersonated session |
| `fetchPublicFile` | SC-009: loopback, private, link-local, metadata, IPv4-mapped and redirect-to-internal targets refused; DNS answer changing between check and connect has no effect; allowlist cannot enable metadata; size and time limits |
| File name and serving table | FR-018/FR-019: SVG, HTML-named-PDF, double extensions, control characters |
| Pending upload claim | FR-007/FR-010: single use, wrong event type, expiry, recurring series, booking failure leaves nothing attached |
| Reuse | FR-033/FR-035: identical refusal for every cause; lock after 5 attempts with the external rate limiter disabled |
| Retention | FR-046: 90/30-day rules, reschedule, seat cancel, abandoned payment, orphan content |

## Manual scenarios

Each maps to a user story in [spec.md](./spec.md). "Refused" always means the same "This file isn't available" result.

### 1. Attach while booking and review as host (US1, US2)

1. As `pro`, add an **Attachments** question (max 2) to an event type.
2. As an attendee, pick a PDF and a PNG; watch per-file progress; confirm.
3. As `pro`: the bookings list shows a paperclip with `2`; booking details list both with `F-<n>`, size and the attendee's name.
4. **Open** the PDF (new tab, browser viewer); **Download** the PNG and compare checksums with the original (`sha256sum`): identical.
5. Try a third file, a `.exe`, an empty file and an over-limit file in the form: each refused with its reason before submitting.
6. As `free`, request the same file URL: refused.

### 2. Attendee changes files (US3)

1. Open the booking link from step 1 in the private window: the Files card lists both files.
2. Replace one: same number, new name and size on the host's view.
3. Use a file number from a **different** booking with this booking link: refused.
4. Move the booking's start into the past (or wait): Add/Replace/Remove are gone and direct requests are refused; Open still works.

### 3. Resources and release (US4)

1. As `pro`, upload a resource on the event type's **Resources** tab; a sixth upload is refused.
2. Open the public booking page: no trace of the resource.
3. Make the event type require confirmation and book it: the Files card does not list the resource and its URL is refused; accept the booking: it appears and the confirmation email links it.
4. Cancel the booking: the link from the email is refused.

### 4. Link import and its limits (US5)

1. Book with a public direct link to a PDF: the booking completes at once; the entry shows "Fetching…" then the file.
2. Book with each of the following and expect "Couldn't fetch" with a generic reason, nothing stored, and no remote text shown anywhere:
   `http://localhost:3000/api/version`, `http://127.0.0.1:5432/`, `http://169.254.169.254/latest/meta-data/`, `http://[::ffff:10.0.0.1]/`, a public URL that redirects to one of these, and a link to an HTML page.
3. Check the server log: one line per import with host, outcome and duration; no full URL.

### 5. Seats (US6)

1. On a seated event type with the question, book two seats as two people, each with a file.
2. Host view: both files, each labelled with its seat attendee.
3. Seat A's link: A's file and resources only. With A's link, request B's file number, then try the bare booking `uid`: both refused.
4. Cancel seat A: A's link shows nothing; B is unaffected.

### 6. Reuse by number (US7)

1. Book again with the same email, choose **Use a file I sent before**, enter the earlier number, enter the emailed code: a copy appears with a new number.
2. Book with someone else's email and their file number: no code reaches you; any code you try gives "couldn't use that file".
3. Enter a non-existent number and a resource's number with a valid code: the same message.
4. Repeat wrong codes: after 5 the challenge is locked.

### 7. Emails, calendar, webhooks (US8)

1. Subscribe a webhook (for example a request bin) to booking created and attachments changed on the event type.
2. Book with files: attendee and host emails list number, name, size and Open; the calendar event lists numbers and names only; the webhook payload has `attachments` as in [contracts/webhooks.md](./contracts/webhooks.md) and its `url` downloads the file without a session.
3. Reschedule: same numbers on the new booking.
4. Remove a file as the attendee: an attachments-changed delivery arrives; the old webhook URL for that file is refused.

### 8. Retention and administration (US9)

1. As administrator, open Admin → Users → edit `pro` → **Storage**: total, file list, Delete; there is no Open action, and no admin route returns content.
2. Impersonate `pro` and request a file URL: refused.
3. Delete a file from Storage: gone for host and attendee; the booking's history shows "File removed" by the administrator.
4. Set a booking's end time 91 days back in the database, then run the clean-up:

   ```bash
   curl "http://localhost:3000/api/cron/booking-attachments-cleanup?apiKey=local-cron-key"
   ```

   Expected: the response counts the deleted file; its row and content are gone; its link is refused. Repeat with an upload that was never booked and a `PendingUpload.expiresAt` in the past.

### 9. Switch off

Turn `booking-attachments` off: the question type, Resources tab, Files card, paperclip and Storage section disappear; upload and file routes are refused; the clean-up route still works. Turn it on again: remaining files are back.
