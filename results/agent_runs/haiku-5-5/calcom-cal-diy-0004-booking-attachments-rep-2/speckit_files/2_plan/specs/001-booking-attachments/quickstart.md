# Quickstart: Booking Attachments

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Data model**: [data-model.md](./data-model.md) | **Contracts**: [contracts/](./contracts/)

This is a validation guide: how to run the feature and check it works end to end. It does not repeat the design. Use the spec's acceptance scenarios as the source of truth.

## Prerequisites

- Local setup as in `agents/rules/reference-local-dev.md` (dependencies, `.env`, database).
- Migrations applied, including the `booking-attachments` flag seed and the file-number sequence.
- `TZ=UTC` for every test command.

## Setup

```bash
# Install and generate
yarn
yarn prisma generate

# Apply migrations to the local database
yarn workspace @calcom/prisma db-migrate

# Start the app
yarn dev
```

Enable the feature flag for local testing. Use the admin flags page (`/settings/admin/flags`) or set the row directly. Flag slug: `booking-attachments`.

Optional operator settings (defaults in brackets):

- `ATTACHMENT_MAX_BYTES` (`26214400`, which is 25 MB). Must not exceed the server body limit.
- `CRON_API_KEY` or `CRON_SECRET`, for the cleanup route.

## Validation scenarios

Run these in order. Each maps to a user story in the spec.

### 1. Attendee attaches files while booking (US1)

1. As a host, add an Attachments question (label, required off, max 3, links on) to an event type.
2. Open the public booking page for that event type. Choose a slot.
3. Attach one PDF from disk. Confirm the upload progress shows and Confirm stays disabled until it finishes.
4. Paste one share link. Confirm.
5. Expected: the booking is created. Both files show with `F-<n>` numbers. A file with a disallowed type is refused before upload, and the message names the accepted types.

### 2. Host reviews and downloads (US2)

1. Open the bookings list as the host. Expected: a count of 2 on the booking.
2. Open the booking. Use Open on the PDF. Expected: it opens in a new tab.
3. Use Download on another file. Expected: same name and identical bytes.
4. Remove a duplicate. Expected: it disappears from the booking. Its number is not reused on the next upload.

### 3. Access control (US2.5, SC-007)

1. Request `GET /api/booking-attachments/<n>` with no uid and no session. Expected: `404`.
2. Request it with the uid of a different booking. Expected: `404`, same body as step 1.
3. Sign in as an unrelated user and request it with a valid uid. Expected: `404`.
4. Sign in as the organizer and request it with no uid. Expected: `200`.

### 4. Attendee edits until start (US3)

1. Open the booking page as the attendee. Expected: the Files card lists all files with name, size, number, uploader name and email.
2. Replace an uploaded file. Expected: same number, new content.
3. Move the clock past the start time (or use a booking that has started). Try to add, replace or remove. Expected: refused, Files card read-only.

### 5. Resources (US4)

1. On an event type, open the Resources tab. Upload 2 files. Try a sixth. Expected: refused.
2. Book the event type. Expected: both resources appear on the booking's Files card and in the first email.
3. Open the public booking page without booking. Expected: no resource is visible or downloadable.

### 6. Reuse (US5)

1. Book once with a file, using `ana@example.com`.
2. Book again with the same email, entering the first file's number and the first booking's uid. Expected: a copy with a new number.
3. Try with a different email. Expected: refused.

### 7. Seats (US6)

1. Run a seated event with 3 seats. Each seat uploads a different file.
2. Host view: all 3 files, with uploader names and emails.
3. Seat view: only that seat's file and the resources.

### 8. Outputs (US7)

1. Make a booking with 2 files.
2. Check the attendee and host confirmation emails, the calendar event description (numbers and names, no links), and a `BOOKING_CREATED` payload. All list the same numbers and names.
3. Confirm the `BOOKING_ATTACHMENTS_CHANGED` payload is signed as other webhooks are.

### 9. Storage view for administrators (US8)

1. As an admin, open the user's page and the Storage section. Expected: total and list with number, name, size and booking date.
2. Confirm there is no Open or Download control.
3. Delete one file. Expected: total drops by its size.

### 10. Retention

1. Run the cleanup route with the cron key.
2. Expected: staged rows older than 24 hours are gone; unreferenced blobs are gone; nothing else changes.

## Automated checks

```bash
# Type check (always before pushing)
yarn type-check:ci --force

# Lint and format
yarn biome check --write .

# Unit and integration tests for the feature
TZ=UTC yarn vitest run packages/features/booking-attachments
TZ=UTC yarn vitest run apps/web/app/api/booking-attachments

# E2E: only with the ready-for-e2e label on the PR
PLAYWRIGHT_HEADLESS=1 yarn e2e
```

## Operator notes

- **Storage**: files live in the `BookingAttachmentBlob` table by default. Plan for database growth. Retention (90 days after booking end, 30 days after cancel or reject) bounds it.
- **External object store**: not available in the first release. It needs a dependency approval (research Decision 2).
- **Email delay**: a slow link can hold up booking emails by up to 90 seconds (FR-010).
- **Feature off**: existing files stay visible until retention removes them. New uploads are refused.
