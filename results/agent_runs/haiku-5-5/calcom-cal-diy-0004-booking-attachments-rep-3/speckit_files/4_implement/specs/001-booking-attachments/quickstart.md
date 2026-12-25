# Quickstart: Booking Attachments

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/)

Validation guide for the feature. Each scenario maps to a user story in the spec. Run it after each PR in the plan's order; later scenarios need the earlier PRs merged.

## Prerequisites

- Repository set up per `agents/rules/reference-local-dev.md` (`yarn`, `.env` with `DATABASE_URL`, `NEXTAUTH_SECRET`, `CALENDSO_ENCRYPTION_KEY`).
- Local database migrated: `yarn workspace @calcom/prisma db-migrate`.
- Prisma types regenerated after schema changes: `yarn prisma generate`.
- Test users from the seed: `free` / `free` and `pro` / `pro`.
- Feature flag enabled locally: in the admin area, or set `enabled = true` on the `booking-attachments` row in `Feature`.
- Optional: `ENABLE_ASYNC_TASKER=false` to run link imports inline, or `true` with a Trigger.dev dev server (`packages/features`, `npx trigger.dev@latest dev`).

## Setup commands

```bash
yarn
yarn workspace @calcom/prisma db-migrate
yarn prisma generate
yarn dev            # web app on http://localhost:3000
```

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/booking-attachments
TZ=UTC yarn vitest run packages/lib/dto packages/features/webhooks
```

Integration tests for the repositories and the sequence run with the database available:

```bash
TZ=UTC yarn vitest run --config <integration config> packages/features/booking-attachments
```

## Scenario A: Attendee uploads and confirms (US1, PR 2 + PR 4)

1. As `pro`, open an event type → Advanced → add an **Attachments** question: label "Upload your resume", max 3, allow links on.
2. Open the public booking page in a private window. Select a 10 MB PDF.
3. **Expect**: the upload starts at once (spinner on the file row); the Confirm button is enabled before the upload ends.
4. Add a second file, then a `.exe` file.
5. **Expect**: the `.exe` is refused before confirmation with the accepted-types message (US1 scenario 5).
6. Confirm the booking.
7. **Expect**: confirmation page shows a Files card with `F-<n>`, name, size, and uploader name and email (FR-020). The file number matches the confirmation email (FR-019).

## Scenario B: Pasted share link (US1, PR 3)

1. In the booking form, paste a public Google Drive share link to a PDF. Click Add.
2. **Expect**: the row shows "Importing…", then the file name and size.
3. Paste a link to an HTML sign-in page instead.
4. **Expect**: the row shows "Couldn't fetch" with the reason "unsupported file type" (FR-016). Nothing is stored as a page.
5. Confirm. **Expect**: the booking succeeds even with the failed link (FR-014), and the failed row appears on the Files card with its remote status and message.
6. Paste `http://127.0.0.1/…` or a cloud metadata address.
7. **Expect**: refused with "URL is not allowed for security reasons" (research R-4).

## Scenario C: Host sees one set of files (US2, PR 4)

1. Open the booking page from the confirmation email link, without signing in.
2. **Expect**: Files card lists the same `F-<n>` numbers as the email.
3. Open the same booking as `pro` on `/bookings`.
4. **Expect**: the row shows a paperclip with the count. The details sheet lists the same files with the same numbers and sizes.
5. Click Open on a file.
6. **Expect**: a new tab shows the file with the browser's viewer. Response headers include `Content-Security-Policy: sandbox` and `X-Content-Type-Options: nosniff`.

## Scenario D: Access rules (US2 scenario 4, SC-005, PR 4)

1. Take a file number, e.g. `F-1042`, and call the open route without a booking uid and without a session.
   ```bash
   curl -i "http://localhost:3000/api/booking-attachments/files/F-1042"
   ```
2. Call it with a different booking uid that does not hold the file. Call it with a non-existent number.
3. **Expect**: all three responses are identical: `404` with the same body (FR-023). Compare the response bodies byte for byte.
4. Call it with the correct booking uid. **Expect** `200` and exact bytes. Compare the checksum with the original file (SC-004):
   ```bash
   curl -s "http://localhost:3000/api/booking-attachments/files/F-1042?booking=<uid>" | shasum -a 256
   shasum -a 256 ./original.pdf
   ```

## Scenario E: Change until start time (US3, PR 5)

1. As the attendee, replace F-1042 with a new file on an upcoming booking.
2. **Expect**: the number is still F-1042, the new name and size show, and the old content is no longer returned (FR-026).
3. As a second attendee on the same booking, try to remove F-1042.
4. **Expect**: refused (FR-028). As the host, remove it. **Expect**: removed and an audit entry shows the actor email and time (FR-029).
5. Change the booking's start time to the past (test helper or DB update), then retry an add.
6. **Expect**: refused with "changes closed" on the Files card (US3 scenario 2).

## Scenario F: Event type resources (US4, PR 6)

1. Open the event type → **Resources** tab. Upload two files.
2. Make a booking of that event type.
3. **Expect**: both resources appear on the booking's Files card, owned by the event type owner, each with its own number. The first confirmation email lists them (FR-035, FR-041).
4. Open the public booking page without a booking link. **Expect**: the resources are not listed or downloadable (FR-036).
5. Upload a sixth resource. **Expect**: refused with the limit message (US4 scenario 3).
6. Remove one resource, then view the earlier booking. **Expect**: the earlier booking keeps its copy (spec Assumption 9, research R-13). This conflicts with US4 scenario 4 as written; the open item in research.md must be confirmed before beta.

## Scenario G: Seated event (US6, PR 6)

1. Create a seated event type with 3 seats. Each seat attaches one file.
2. Host opens booking details. **Expect**: all three files with uploader names and emails (FR-039).
3. Open seat 1's seat link. **Expect**: seat 1's file and the resources only (FR-040).

## Scenario H: Reuse by number (US5, PR 6)

1. Book event type A as `a@example.com` with a file. Note its number.
2. Book event type B on the same instance with `a@example.com`. In the Attachments question choose reuse and enter the number.
3. **Expect**: a copy appears with a new number and the same checksum (US5 scenario 1).
4. Repeat with `b@example.com`, or a number that does not exist.
5. **Expect**: the same generic error, with no hint which check failed (FR-033).

## Scenario I: Admin storage (US7, PR 7)

1. As an admin, open Settings → Admin → Users → Edit for `pro`.
2. **Expect**: a Storage section with total bytes and one row per file (number, name, size, booking date).
3. Delete one file. **Expect**: removed from the booking's Files card and the total drops (US7 scenario 2).
4. **Expect**: no open or download action exists in this view (FR-050).
5. As a non-admin, request the Storage page or its data route. **Expect**: refused (FR-052).

## Scenario J: Retention (FR-046..048, PR 7)

1. Stage an upload, then set its `expiresAt` into the past in the DB.
2. Run the retention route locally with the cron secret:
   ```bash
   curl -i -H "Authorization: Bearer $CRON_API_KEY" "http://localhost:3000/api/cron/bookingAttachmentRetention"
   ```
3. **Expect**: the staged row is deleted and the log records the deletion.

## Scenario K: Feature flag off (FR-054, PR 1 onward)

1. Turn the `booking-attachments` flag off.
2. **Expect**: no Attachments question in the booking form, no Files card, no paperclip, no email section, no `attachments` in webhook payloads. Stored files still exist and follow retention (Edge Case, flag turned off).

## Done when

- All scenarios A–K pass in the environment for the PRs merged so far.
- `yarn type-check:ci --force` and `yarn biome check --write .` are clean.
- New code is covered by unit tests at about 80% or more (testing-coverage-requirements).
