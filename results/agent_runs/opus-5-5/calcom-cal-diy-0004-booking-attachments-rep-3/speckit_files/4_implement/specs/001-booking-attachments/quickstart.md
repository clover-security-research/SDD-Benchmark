# Quickstart: Validating Booking Attachments

This guide shows how to prove the feature works end to end. Endpoint shapes are in [contracts/](./contracts/), entities in [data-model.md](./data-model.md), and design decisions (R-n) in [research.md](./research.md).

## Prerequisites

- A local setup per `agents/rules/reference-local-dev.md`: `yarn`, a `.env` copied from `.env.example`, and Postgres running.
- Apply migrations and regenerate types:
  ```bash
  yarn workspace @calcom/prisma db-migrate
  yarn prisma generate
  ```
- Turn on the flag (it is seeded disabled). Use Settings → Admin → Features → `booking-attachments`, or:
  ```sql
  UPDATE "Feature" SET enabled = true WHERE slug = 'booking-attachments';
  ```
- Optional `.env` settings for the scenarios below:
  ```bash
  BOOKING_ATTACHMENTS_MAX_FILE_SIZE_MB=25
  BOOKING_ATTACHMENTS_LINK_HOST_ALLOWLIST=nextcloud.internal.test
  CRON_API_KEY=local-cron-key
  ```
- Start the app with `yarn dev`. Test users: `pro:pro` (host), `free:free` (unrelated user), plus an admin user from the seed.
- Link imports and deferred emails run through the tasks cron. Locally, trigger it by hand:
  ```bash
  curl -s -H "authorization: $CRON_API_KEY" http://localhost:3000/api/tasks/cron
  ```

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/booking-attachments
TZ=UTC yarn vitest run packages/features/form-builder packages/features/bookings/lib/handleNewBooking
TZ=UTC yarn vitest run packages/lib/CalEventParser packages/emails
```

The unit and integration suites must cover the following.

| Area | Expected |
|---|---|
| `sanitizeAttachmentFileName` | path separators, control and bidi characters, quotes, CRLF and overlong names are cleaned. The extension is kept |
| `toDirectDownloadUrl` | the Drive, Dropbox, OneDrive and Box table in R6 |
| `safeFetch` | refuses `127.0.0.1`, `[::1]`, `10.x`, `169.254.169.254`, `metadata.google.internal`, IPv4-mapped IPv6, a DNS name resolving to a private IP, and redirect hops to any of these. Allows an allowlisted host. Aborts at the size cap and at 60 s (fake timers). Maps 401/403/404/5xx and `200 text/html` to the fixed reasons |
| Inline policy | PDF, PNG, JPEG, GIF, WebP and TXT with matching extension and magic bytes → inline. SVG, HTML, XML, mismatched type/extension and wrong magic bytes → `attachment` + `application/octet-stream`. `nosniff` is always set |
| Byte identity (SC-005) | for every accepted extension, upload → download returns an identical sha256, through both the DB driver and an S3 driver test double |
| Claim | wrong session, a second claim, another field, another event type and an expired upload all fail, and the booking transaction rolls back (no booking row) |
| Limits | concurrent adds at `maxFiles − 1` → exactly one succeeds (R11). Per-seat limits are independent |
| Access matrix (SC-007) | see "Security matrix" below. Every row is an automated test against the access service |
| Reuse | valid file link → copy with new number. Number only, different email, other seat or resource → refused with an identical response |
| Retention | unclaimed > 24 h, ended > 90 d, cancelled > 30 d and orphan `StoredFile` are all deleted. Bookings inside these windows are untouched. Runs with the flag off |
| Webhook payload | `attachments` mapped with no internal fields. `BOOKING_ATTACHMENTS_CHANGED` fires for every action listed in [contracts/webhooks.md](./contracts/webhooks.md) |

## Manual end-to-end scenarios

### 1. Attendee uploads and links (US1, US5)

1. As `pro`, open an event type, then Advanced → Booking questions. Add an **Attachments** question with max 3, links allowed and required.
2. Open the public booking page in a private window and pick a 4 MB PDF. A progress bar completes before you press Confirm.
3. Try an `.exe` and a 30 MB file. Each is rejected without a network request (check DevTools).
4. Choose **Add from a link** and paste a public Google Drive `/file/d/<id>/view` link. Confirm.
5. **Expected**: the booking succeeds. The success page's Files card shows the PDF as ready and the link as importing.
6. Run the tasks cron. The link becomes ready, and the emails (check Mailhog) list both files with `F-n`, name, size and an Open link. The calendar event description lists numbers and names with no links.
7. Download the PDF as the host and compare it with the original:
   ```bash
   sha256sum original.pdf downloaded.pdf
   ```
   The hashes are identical.

### 2. Failed link (US1 scenario 6)

Paste a Drive link that isn't shared and confirm. After the cron runs, the entry shows "Couldn't fetch · 403 · permission denied", and the booking stays confirmed. Share the file, press **Retry** on the Files card and run the cron. The entry is now ready under the same number.

### 3. Host management (US2)

1. As `pro`, open Bookings. The booking shows a paperclip with the count.
2. Open the details sheet. Open on the PDF opens a new tab. Download keeps the original name.
3. Remove a file. It disappears from the sheet and the booking page, and the booking history shows "File removed" with `pro`'s email.

### 4. Attendee changes (US3)

Use the booking link from the confirmation email, before the start time. Add a file, replace it (the number is kept) and remove it. After each step, check the audit entry and the `BOOKING_ATTACHMENTS_CHANGED` delivery (for example to a local `npx http-echo-server` subscriber). Then move the booking's start into the past, or cancel it: the controls disappear and download still works.

### 5. Resources (US4)

1. Upload 2 files on the event type's **Resources** tab, then try a sixth upload (with 5 present). It is refused.
2. Book the event. The Files card and email list the resources. The public booking page doesn't show them.
3. Paid event type: before payment the resources are hidden from the attendee, and they appear after payment succeeds (test payment app).
4. Requires-confirmation event type: resources are hidden while the booking is pending and appear after the host accepts.

### 6. Seats (US6)

1. On a seated event type with "show attendees" **on**, book two seats, A and B, each with a resume.
2. The host sees both files.
3. A's seat link shows only A's resume plus resources. Calling route 4 with A's seat credential and B's `attachmentId` returns `404`.
4. A's email has links carrying A's seat `referenceUid` and never the booking uid.

### 7. Reuse (US7)

Book twice with the same email. On the second booking, reuse the first booking's file link and you get a copy with a new number. Repeat with only `F-n` (refused), and from a booking made with a different email (refused, with the same response).

### 8. Admin storage (US8)

As an admin, go to Settings → Admin → Users → `pro` → Edit → **Storage**.

- The total and the list show the number, size, type, status and dates. There are no names and no Open/Download controls.
- Delete a file. It disappears for the host and attendee, and the audit entry shows the admin.
- Request a file URL without a credential while signed in as the admin (not a host on that booking). You get `404`.

### 9. Security matrix (SC-007)

Request `GET /api/booking-attachments/files/<id>` as each requester below. All of them must fail:

| Requester | Expected |
|---|---|
| `free` signed in, no credential | 404 |
| Round-robin host on the same event type, not assigned the booking | 404 |
| Team admin of the event's team, not a participant | 404 |
| Instance admin, no credential | 404 |
| Other seat's credential | 404 |
| No session or credential, file number only | no route accepts a number |
| Unclaimed upload id with a valid booking credential for another booking | 404 |

Link import aimed at `http://169.254.169.254/latest/meta-data`, `http://localhost:3000/api/me`, or a host that redirects there:

| Expected |
|---|
| `FAILED` / `BLOCKED_ADDRESS`, and nothing is stored |

### 10. Flag off (FR-050)

Disable `booking-attachments`.

- The question disappears from the booker and the Resources tab disappears.
- The upload, add, link, retry and reuse routes return 403.
- Existing files still open for host and attendee.
- The retention cron still deletes due files:
  ```bash
  curl -s -H "authorization: $CRON_API_KEY" http://localhost:3000/api/cron/booking-attachments-retention
  ```

### 11. Abuse controls (edge cases)

- Upload repeatedly from one client without booking. After the pending caps (25 files or 125 MB), the route returns 429 `pending_upload_limit`.
- Submit a booking with an `uploadRef` from another browser session. The booking is refused with `attachment_claim_failed`, and no booking row exists.
