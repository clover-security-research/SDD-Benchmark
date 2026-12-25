# Quickstart: validating Booking Attachments

A run guide for proving the feature works end to end. Contracts are in [contracts/](./contracts/), entities in [data-model.md](./data-model.md), decisions in [research.md](./research.md).

## Prerequisites

- Local setup per `agents/rules/reference-local-dev.md` (`yarn`, `.env`, database migrated, seeded users `pro:pro`, `free:free`, and an admin user).
- `CRON_API_KEY` and `CRON_SECRET` set in `.env` (needed to drain the task queue and run retention locally).
- A second browser profile or private window for the attendee.

## Setup

```bash
yarn workspace @calcom/prisma db-migrate     # applies the attachments migrations
yarn prisma generate
yarn dev                                      # web app on http://localhost:3000
```

1. Sign in as the admin, open **Settings → Admin → Features**, switch on `booking-attachments`.
2. Optional environment (restart after changing):

   | Variable | Use in this guide |
   |----------|-------------------|
   | `ATTACHMENTS_MAX_FILE_SIZE_MB=1` | Makes the size-limit scenarios quick. |
   | `ATTACHMENTS_LINK_ALLOWED_INTERNAL_HOSTS=localhost:8089` | Lets scenario 5 import from a local file server. |
   | `ATTACHMENTS_STORAGE=s3` + `ATTACHMENTS_S3_*` | Repeat scenarios 1–3 against a local S3-compatible server. |

3. To process queued work on demand:

   ```bash
   curl -H "Authorization: Bearer $CRON_SECRET" http://localhost:3000/api/tasks/cron
   curl "http://localhost:3000/api/cron/attachments-retention?apiKey=$CRON_API_KEY"
   ```

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/attachments packages/lib/bookings/attachments
TZ=UTC yarn vitest run packages/features/bookings/lib/getBookingResponsesSchema.test.ts
TZ=UTC yarn test                               # full unit suite before pushing
```

Expected: no type errors; all suites green. The attachments suites include the access matrix (SC-008), link destination rules (SC-009), presentation table (SC-010), retention selection (SC-011) and resource release (SC-012).

End-to-end specs (run only when asked; they need the `ready-for-e2e` label in CI):

```bash
PLAYWRIGHT_HEADLESS=1 yarn e2e apps/web/playwright/booking-attachments.e2e.ts
```

## Manual scenarios

Keep a small PDF, a PNG, an SVG containing a `<script>` element, an HTML file renamed to `fake.pdf`, and a file just over the size limit at hand. Record `sha256sum` of each.

### 1. Attendee attaches files while booking (Story 1)

1. As `pro`, add an **Attachments** question (max 3, links allowed, required) to an event type. Confirm a second Attachments question cannot be added.
2. In the private window open the booking page, pick the PDF and the PNG. Each shows as uploaded before you press Confirm.
3. Try the over-limit file and a `.exe`: each is refused with its reason; the form is otherwise unaffected.
4. Confirm the booking.

Expected: the success page shows a Files card with two files and two different `F-` numbers. Removing all files before confirming blocks the booking with a "required" message. Replaying the same booking request (same `ref` values) is refused.

### 2. Host reviews files (Story 2)

1. As `pro`, open **Bookings**: the booking shows a paperclip with `2`.
2. Open the details sheet: both files listed with name, size, number and the attendee's name. Download each and compare `sha256sum` with the originals.
3. Sign in as `free` (not a host) and request `/api/attachments/files/<n>` with and without `?b=<some other booking uid>`, and for a number that does not exist.

Expected: identical digests; all three requests by `free` return the same `404` body. The same is true when signed in as the admin.

### 3. Opening is safe (Story 2, scenario 6)

1. Book again attaching the scripted SVG and `fake.pdf`.
2. As the host press **Open** on the genuine PDF, the PNG, the SVG and `fake.pdf`. Inspect response headers in dev tools.

Expected: the PDF and PNG display in a new tab; the SVG and `fake.pdf` are saved, not rendered; no script runs; headers match contracts/http-api.md; saved bytes match the originals. Repeat in Chromium, Firefox and Safari (this is the cross-browser check noted in research.md D5).

### 4. Attendee changes files after booking (Story 3)

From the booking link: add a file, replace one (number unchanged, old content no longer returned), remove one. Check the host sheet after each step and the booking's activity history.
Then present another booking's uid with a file number from this booking, and try a change on a booking whose start time has passed or that is cancelled.

Expected: changes appear for the host; history shows file added/replaced/removed attributed to the attendee and marked as not verified by sign-in; cross-booking and late requests get the one refusal.

### 5. Add from a link (Story 4)

1. Serve a folder locally on port 8089 with one PDF and one HTML page (any static file server).
2. Book pasting `http://localhost:8089/doc.pdf` (allowed by the env var above). The booking completes at once; the file becomes ready shortly after, with a number, name and size.
3. Book pasting, in turn: the HTML page; `http://127.0.0.1:3000/api/version`; `http://169.254.169.254/latest/meta-data/`; a public URL that redirects to `http://localhost:3000/`; a link to a file over the limit.

Expected: every booking in step 3 succeeds; each entry shows "Couldn't fetch" with a cal.diy-written reason; the web server log shows no request reached the instance or the metadata address; the application log has the link's host name, outcome and duration but not the full link. Confirmation emails for these bookings arrive after the import finishes or about 90 seconds after booking; a booking without links sends immediately.

### 6. Resources (Story 5)

1. On an event type open the **Resources** tab, upload two files; a sixth upload is refused.
2. Book it. The Files card and the confirmation email list both resources with their own numbers; the public booking page shows nothing before booking.
3. Repeat on an event type that requires confirmation, and on a paid one: before acceptance or payment, the booking link lists and opens no resources; afterwards it does; after cancelling it does not again. The host sees them throughout.
4. Remove a resource from the event type and reopen the earlier booking: its copy is still there.

### 7. Seated events (Story 6)

Book two seats as two people, one file each.

Expected: the host sees both files labelled by attendee. Each seat link lists only its own file plus resources and neither the other attendee's name nor email. Using seat A's link, or the bare booking link, with seat B's file number returns the one refusal for open, replace and remove. Each attendee's email lists only their own file.

### 8. Reuse by number (Story 7)

1. Book twice with the same attendee email. On the second booking choose **Reuse a file**, request the code, enter the first booking's file number and the code from the email.
2. From a third booking made with that email but without access to its inbox, try the number with guessed codes; then try numbers of a resource, a deleted file and a non-existent file.

Expected: step 1 attaches a copy under a new number, the original untouched. Every attempt in step 2 shows the same "can't reuse this file" message, and after a few attempts further ones are temporarily refused.

### 9. Emails, calendar, webhooks (Story 8)

Create a webhook subscribed to booking created, rescheduled and attachments changed (a local request catcher is enough). Book with a file whose name contains `<img src=x onerror=alert(1)>.pdf`, then add a file, then reschedule.

Expected: payloads match contracts/webhooks.md; numbers are unchanged after reschedule; the calendar event description lists numbers and names only; the name appears as plain text everywhere.

### 10. Operators and retention (Story 9)

1. As admin open **Settings → Admin → Users → (pro) → Edit**: the Storage section shows the total and the file list with Delete and no Open or Download. Delete one file; it disappears for the host and the history records an administrator deletion. As a non-admin the Storage procedures are refused.
2. Upload a file on a booking page and abandon it. In the database, move that pending upload's `expiresAt` into the past; move one booking's end time back 91 days; cancel another booking and move its files' `closedAt` back 31 days. Run the retention URL.

Expected: the pending upload, the old booking's files and the cancelled booking's files are gone, and no stored content remains for them (`AttachmentContent` has no unreferenced rows; with S3, the objects are gone). Event type resources are untouched.

### 11. Switch off

Turn `booking-attachments` off.

Expected: the question disappears from booking pages and bookings still go through; uploads, links, changes and reuse are refused; the Files card is hidden; hosts can still open and remove existing files; the retention URL still works.
