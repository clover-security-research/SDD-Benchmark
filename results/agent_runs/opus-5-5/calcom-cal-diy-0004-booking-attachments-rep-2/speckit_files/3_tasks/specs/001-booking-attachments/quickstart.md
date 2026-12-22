# Quickstart: Validating Booking Attachments

This guide checks, end to end, that the feature meets [spec.md](./spec.md). Endpoint shapes are in [contracts/](./contracts/), and fields and states are in [data-model.md](./data-model.md). This guide does not contain implementation code.

## Prerequisites

- A local setup per `agents/rules/reference-local-dev.md`: `yarn`, `.env` with `DATABASE_URL`, `CALENDSO_ENCRYPTION_KEY`, `NEXTAUTH_SECRET`, `CRON_API_KEY`.
- Database migrated and types generated:
  ```bash
  yarn workspace @calcom/prisma db-migrate
  yarn prisma generate
  ```
- App running: `yarn dev`, which serves the web app at `http://localhost:3000`.
- Feature flag on: sign in as an admin, go to **Settings → Admin → Flags**, and enable `booking-attachments`.
- Test users `pro:pro` (host) and `free:free` (non-host). Also create an admin user, or use the seeded admin.
- Sample files in `/tmp/att/`:
  - `resume.pdf`
  - `photo.png`
  - `plan.svg` (containing `<script>alert(document.cookie)</script>`)
  - `fake.pdf` (HTML content renamed)
  - `scripted.pdf` (contains an `/OpenAction` JavaScript `app.alert`)
  - `notes.docx`
  - `empty.txt` (0 bytes)
  - `big.bin`, renamed `big.pdf` (26 MB)
  - `tool.exe`
- Record checksums with `sha256sum /tmp/att/*`.

## Automated checks

```bash
yarn type-check:ci --force
TZ=UTC yarn vitest run packages/features/booking-attachments
TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/bookings/attachments packages/trpc/server/routers/publicViewer/bookingAttachments
TZ=UTC yarn vitest run apps/web/app/api/booking-attachments
PLAYWRIGHT_HEADLESS=1 yarn e2e apps/web/playwright/booking-attachments.e2e.ts   # needs ready-for-e2e in CI
```

**Expected**: all tests pass, and coverage of `packages/features/booking-attachments` is ≥ 80%.

## Manual scenarios

Each scenario lists its spec references and expected outcome.

### 1. Attach while booking (US1, FR-001–FR-007, SC-001, SC-002)

1. As `pro`, open an event type, go to **Advanced → Add question**, and pick type **Attachments**. Set the label to "Upload your resume", required on, max files 3, allow links on. Save.
2. Open the public booking page in a private window. Pick `resume.pdf` and `photo.png`.
   - **Expected**: each file shows upload progress immediately.
3. Pick `tool.exe`, `empty.txt` and `big.pdf`.
   - **Expected**: each is rejected at once with a message naming the accepted types, "empty" or the 25 MB limit.
4. Try to add 2 more files.
   - **Expected**: the picker stops at 3.
5. Confirm.
   - **Expected**: the booking succeeds.
6. Replay the booking request with `curl` and 4 `uploadRef`s.
   - **Expected**: 400. Replay the original request with the same refs: the booking fails with `ATTACHMENT_CLAIM_FAILED` naming the file.
7. As `pro`, download both files from the booking details and compare `sha256sum`.
   - **Expected**: identical to the originals (SC-002).
8. Repeat steps 1–5 on a seated, recurring, paid (test Stripe) and requires-confirmation event type.
   - **Expected**: files are attached in every case. Paid: attached before the payment page. Recurring: the same `F-n` on every occurrence.

### 2. Host review (US2, FR-016–FR-018, FR-026, FR-027, SC-004, SC-006)

1. Go to `/bookings`.
   - **Expected**: a paperclip with "2" on the booking. Bookings without files show nothing.
2. In the details, **Open** the PDF and the PNG.
   - **Expected**: they render in a new tab. `curl -I` shows `Content-Disposition: inline`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer` and the CSP from research R8.
3. Book again with `plan.svg`, `fake.pdf`, `scripted.pdf` and `notes.docx`. Open each as the host.
   - **Expected**:
     - SVG and DOCX download, with `Content-Disposition: attachment`.
     - `fake.pdf` is shown by the PDF viewer as broken, and no HTML renders.
     - `scripted.pdf` shows no alert with access to `document.cookie` for the app origin, and no app requests are made with the session.
4. Remove one file.
   - **Expected**: it disappears from the list. Its link returns 404. The booking history shows "File removed" with the actor and number. A `BOOKING_ATTACHMENTS_CHANGED` delivery appears (use a request-bin webhook).
5. Access-matrix checks with `curl` against `GET /api/booking-attachments/files/F-n`:

   | Request | Expected |
   |---|---|
   | as `free` | 404 |
   | as an admin who is not a host | 404 |
   | as a round-robin host on the event type who was not assigned | 404 |
   | as a collective co-host | 200 |
   | with no credentials and a valid number | 404 |
   | with a random token | 404 |

### 3. Attendee Files card (US3, FR-020–FR-022)

1. Open `/booking/<uid>` from the confirmation email.
   - **Expected**: the Files card lists the files and resources.
2. **Add**, **Replace** and **Remove** a file.
   - **Expected**: the number is kept on Replace, and the old content is unreachable through that number. The host view and webhooks reflect each change.
3. Try to Replace or Remove a resource.
   - **Expected**: not offered in the UI, and the API returns 404/409.
4. Set the booking start in the past (or cancel it) and reload.
   - **Expected**: read-only. Direct API calls return `NOT_EDITABLE`.

### 4. Link import (US4, FR-008–FR-013, SC-003, SC-005)

1. Book with a public Google Drive "view" link, a Dropbox `dl=0` link, and a Drive link without permission.
   - **Expected**: the booking returns immediately. The first two become READY with the real file bytes. The third becomes FAILED with "Couldn't fetch – permission denied" and the HTTP status.
2. Start `python3 -m http.server 8099` locally. Book with each of:
   - `http://127.0.0.1:8099/x.pdf`
   - `http://169.254.169.254/latest/meta-data/`
   - a public URL that 302-redirects to `http://127.0.0.1:8099/x.pdf`
   - a hostname whose DNS resolves to `10.0.0.5`
   - **Expected**: all FAILED with "address not allowed". The local server log shows **no** request.
3. Set `BOOKING_ATTACHMENTS_LINK_IMPORT_ALLOWED_HOSTS=127.0.0.1:8099`, restart, and repeat the first URL.
   - **Expected**: READY. The metadata URL is still refused.
4. Serve a 30 MB file without `Content-Length` (chunked).
   - **Expected**: FAILED with "too large". Server memory stays bounded, and the download is aborted early.
5. Check the logs.
   - **Expected**: one `link-import` line per import, with the host and no URL or query.

### 5. Resources (US5, FR-028–FR-030)

1. On the event type's **Resources** tab, upload 2 files.
   - **Expected**: a 6th upload (after 5) is refused with a message naming the limit.
2. As `free`, call the resources tRPC procedure or the route for that event type.
   - **Expected**: refused.
3. Fetch the public booking page data (`getPublicEvent`).
   - **Expected**: no resource names or URLs.
4. Book.
   - **Expected**: both resources appear on the booking with the owner as uploader and are linked in the confirmation email.
5. Replace a resource on the event type.
   - **Expected**: the earlier booking still serves the old bytes.

### 6. Emails, calendar, webhooks (US6, FR-032–FR-037, SC-007)

1. With a local mail catcher, book with an upload, a quick link and a resource.
   - **Expected**: the attendee and organizer emails list `F-n`, name, size and an Open link for each file. Each link opens only that file, and changing the number in the URL returns 404.
2. Book with a link to a slow server (for example one that sleeps 120 s).
   - **Expected**: the emails arrive after about 90 s (at most about 150 s with the tasker fallback) and show that file as "importing".
3. Use a file named `<img src=x onerror=alert(1)>"\r\nBcc: x@y.z.pdf`.
   - **Expected**: shown literally in the emails, the page and the ICS. The download header is sanitized.
4. Check the calendar event description.
   - **Expected**: `F-n name` lines and no links. On a seated booking, resources only.
5. Check the `BOOKING_CREATED` payload.
   - **Expected**: contains `attachments` per contracts/webhooks.md. `GET` on `url` returns the file.
6. Reschedule the booking.
   - **Expected**: the same numbers and links. The reschedule email and `BOOKING_RESCHEDULED` list them.

### 7. Reuse (US7, FR-023–FR-025)

1. Book twice with the same email. On booking 2's Files card, paste the file link from booking 1's email.
   - **Expected**: a copy with a new number, marked reused.
2. Try `F-<n>` alone.
   - **Expected**: refused.
3. Try the right reference from a booking made with a different email.
   - **Expected**: refused, with the identical message.
4. Try a non-existent number.
   - **Expected**: refused, with the identical message.
5. Delete the original via the admin view, then retry a valid reference.
   - **Expected**: "File no longer available". The existing copy still opens.

### 8. Seats (US8, FR-022, FR-031)

1. Book 3 seats, each with a file.
   - **Expected**: the host sees 3 files grouped by uploader.
2. Open each seat link.
   - **Expected**: only the seat's own file and resources are listed. Opening another seat's `F-n` with this seat's link returns 404.
3. Use the plain booking uid without a seat reference.
   - **Expected**: no seat files are listed.

### 9. Admin storage (US9, FR-041–FR-043)

1. Go to **Settings → Admin → Users → pro → Edit → Storage**.
   - **Expected**: the total and count match the sum of `pro`'s booking files. The list shows number, category, size and booking date, with no names and no open action.
2. Delete a file.
   - **Expected**: the total drops. The history shows "File removed" by the admin, and the webhook fires.
3. As a non-admin, call `viewer.admin.bookingAttachments.userStorage`.
   - **Expected**: refused.

### 10. Retention (US10, FR-039, SC-008)

1. Use SQL to move bookings' `endTime` to 91 days and 89 days ago. Run the cancel flow on a third booking, then set that booking's attachments' `expiresAt` to the past (simulating 31 days). Also leave a staging upload older than 24 h.
2. Run:
   ```bash
   curl -X POST -H "authorization: $CRON_API_KEY" http://localhost:3000/api/cron/booking-attachments-cleanup
   ```
   - **Expected**: the 91-day, cancelled and staging files are gone, with their bytes gone from `StoredFileContent`. The 89-day files remain. A reused copy whose original was deleted still opens.
3. Reschedule a booking, then run the clean-up.
   - **Expected**: the moved files are retained.

### 11. Flag off (edge case)

Disable `booking-attachments`.

- **Expected**: existing files still list and open, and retention still runs. Upload, link, reuse and resource upload return `FEATURE_DISABLED`, and the question is hidden on the booker.
