# Quickstart: Booking Attachments

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

This guide shows how to run the feature locally and check the main scenarios. It does not include code. Tests, migrations, and implementation belong to `tasks.md` and the implementation step.

## Prerequisites

- Repository setup from `agents/rules/reference-local-dev.md` (`yarn`, `.env` from `.env.example`, database running).
- Migrations for this feature applied (PR 1): `yarn workspace @calcom/prisma db-migrate`.
- Trigger.dev is optional. Without it, set `ENABLE_ASYNC_TASKER=false` to use the synchronous fallback (research R5).

## Environment

Add to `.env` for local runs (defaults apply when unset):

```bash
BOOKING_ATTACHMENTS_MAX_FILE_BYTES=26214400
BOOKING_ATTACHMENTS_STORAGE_BACKEND=database
BOOKING_ATTACHMENTS_MAX_TOTAL_BYTES=10737418240
BOOKING_ATTACHMENTS_STAGE_RATE_LIMIT=30
ENABLE_ASYNC_TASKER=false
```

## Enable the feature

The flag is seeded off. Turn it on for local testing:

1. Sign in as the admin test user.
2. Open the admin feature flags page and switch `booking-attachments` on.

Or directly in the database:

```sql
UPDATE "Feature" SET "enabled" = true WHERE "slug" = 'booking-attachments';
```

## Validation scenarios

Each scenario maps to spec acceptance criteria. Run them in order.

### S1. Attachments question on the booking form (US1, FR-001)

1. Open an event type, edit the booking questions, add **Attachments** with label "Resume", max 3, required off, links on.
2. Open the public booking page for that event type.
3. Expect the Attachments question to be visible.

Turn the flag off and reload: the question is hidden (spec edge case, "Feature flag turned off").

### S2. Upload and confirm without re-upload (US1 AS1, AS2, FR-007, SC-006)

1. Select a PDF. The upload starts at once and shows progress.
2. Select a second file while the first is still uploading if you can slow the network. Confirm waits for both and then submits.
3. Confirm again after the first upload has finished. Check the server log: the finished file is not uploaded again.
4. Open the host's booking details. Both files are listed with `F-<n>` numbers.

### S3. Rejections before submit (US1 AS5–AS8, FR-003, FR-004)

| Input | Expected |
|-------|----------|
| `.exe` file | Rejected before upload, message names accepted types |
| 0-byte `.pdf` | Rejected before upload |
| File above `BOOKING_ATTACHMENTS_MAX_FILE_BYTES` | Rejected with the limit in the message |
| Fourth file on a max-3 question | Refused with the limit message |
| Required question, nothing attached | Booking not created, question flagged |

Check the server directly (session-free staging route):

```bash
curl -s -o /dev/null -w "%{http_code}\n" -X POST \
  -F "eventTypeId=<id>" -F "questionKey=resume" \
  -F "file=@./test.exe" \
  http://localhost:3000/api/booking-attachments/staged
# expected: 400
```

### S4. Share link success and failure (US1 AS3, AS4, FR-009–FR-014)

1. Paste a direct-download URL to a small PDF you host on a public address. Confirm.
2. Expect the booking to be created, the file to show `F-<n>` after the import, and the file to stay after the source is removed.
3. Paste a URL that returns `text/html` (for example a sign-in page). Confirm.
4. Expect the booking to be created, and the entry to read "Couldn't fetch" with the remote status and message.

Private addresses: follow the webhook URL rule as the spec requires. Whether private-network addresses are allowed is a security-review decision (research R4). Test both the allowed and refused cases once that decision is recorded.

### S5. Serving rules (FR-017–FR-020, SC-007)

```bash
# Unknown or wrong-booking publicId: uniform 404
curl -s -o /dev/null -w "%{http_code}\n" \
  "http://localhost:3000/api/booking-attachments/files/<publicId>?bookingUid=<other-uid>"
# expected: 404

# File number alone opens nothing
curl -s -o /dev/null -w "%{http_code}\n" \
  "http://localhost:3000/api/booking-attachments/files/F-1042"
# expected: 404
```

Check the headers on a PDF or SVG response:

```bash
curl -sI "http://localhost:3000/api/booking-attachments/files/<publicId>?bookingUid=<uid>" \
  | grep -iE "content-security-policy|x-content-type-options|content-disposition|referrer-policy"
```

Expected: `Content-Security-Policy: sandbox; default-src 'none'`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`. For a file whose stored type is `text/html`, expect `Content-Disposition: attachment` and `application/octet-stream`.

### S6. Replace, remove, reuse (US3, US4, FR-022, FR-024, FR-025)

1. As the attendee, replace a file. Its `F-<n>` number is unchanged, and the old download now returns 404.
2. Remove a file. The count stays within the limit.
3. Reuse F-<n> from an earlier booking with the same email. A copy appears with a new number, and the original is unchanged.
4. Reuse with a different email, an unknown number, and an empty email. All three give the same message.

### S7. Lock after start and on cancel (US3 AS4, AS5, FR-022)

1. Move the booking start time to the past (test helper or DB update), then open the booking page. The Files card is read-only; files still open and download.
2. Cancel a future booking. The Files card is read-only.

### S8. Resources (US5, FR-028–FR-031)

1. On an event type, open the **Resources** tab (visible only when the flag is on) and upload 5 files. The sixth upload is refused.
2. Book the event type. The resources appear on the attendee's Files card and in the first email.
3. Remove a resource. Earlier bookings keep their copy.
4. On a paid event type, confirm the resources are hidden until payment completes.

### S9. Seated events (US6, FR-018, FR-032, SC-008)

1. Create a seated event with 3 seats.
2. Seat A attaches a resume. Seat B's booking link does not show it, and the serve route returns 404 for seat B's link.
3. The host's booking details show both seats' files with uploader names and emails.

### S10. Emails, calendar, webhooks (US7, FR-033–FR-035)

1. Create a booking with two files. Check the attendee and host emails: each lists `F-<n>`, name, size, and an Open link.
2. Check the calendar event description: numbers and names, no links.
3. Subscribe a webhook to `BOOKING_CREATED` and to `BOOKING_ATTACHMENTS_CHANGED`. Check that the payload has the `attachments` array and the signature header.

### S11. Admin storage (US8, FR-038–FR-040, SC-009)

1. Open the admin edit page for a user who organizes bookings with files. The Storage section shows total bytes and the list (number, name, size, booking date).
2. Confirm there is no Open or Download action.
3. Delete a file. It disappears from the booking, and booking history shows the admin's email.
4. Open the admin attachments page. It shows the instance total.
5. Requests for file content as the admin role return 403 (`ATTACHMENT_CONTENT_FORBIDDEN`).

### S12. Retention and expiry (FR-008, FR-036)

Run the retention cron locally (the route is protected like other cron routes):

```bash
curl -s -H "Authorization: Bearer $CRON_API_KEY" \
  http://localhost:3000/api/cron/booking-attachments-retention
```

Check that:
- staged uploads older than 24 hours are deleted,
- booking files past `retainUntil` are deleted (set `retainUntil` in the past in the DB to test).

## Automated checks

```bash
TZ=UTC yarn vitest run packages/features/booking-attachments
yarn type-check:ci --force
yarn biome check --write .
```

Playwright E2E for the attendee and host flows runs only with the `ready-for-e2e` label on the PR (`agents/rules/ci-check-failures.md`).

## Done when

- S1–S12 pass on a local instance with the flag on.
- Unit and integration tests for the security rules in S5 and S9 pass.
- `yarn type-check:ci --force` passes.
- Security review has recorded decisions for the private-network policy and the DNS-rebinding residual (research R4).
