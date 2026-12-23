# Quickstart: Booking Attachments Validation

This guide is for a local development checkout after the feature is implemented.

## Prerequisites

- Node/Yarn version supported by the repository and a running local PostgreSQL database.
- A private S3-compatible test bucket (for example, a local MinIO instance) and credentials. Configure these settings:

```bash
export BOOKING_ATTACHMENTS_S3_ENDPOINT="http://127.0.0.1:9000"
export BOOKING_ATTACHMENTS_S3_REGION="us-east-1"
export BOOKING_ATTACHMENTS_S3_BUCKET="cal-booking-attachments-test"
export BOOKING_ATTACHMENTS_S3_ACCESS_KEY_ID="minioadmin"
export BOOKING_ATTACHMENTS_S3_SECRET_ACCESS_KEY="minioadmin"
export BOOKING_ATTACHMENTS_MAX_FILE_BYTES="26214400"
export CALCOM_KEYRING_CREDENTIALS_CURRENT="LOCAL"
export CALCOM_KEYRING_CREDENTIALS_LOCAL="<base64url-encoded-32-byte-key>"
```

The S3 endpoint must support path-style bucket addressing and SigV4. Keep the bucket private. Link source URLs are encrypted using the existing `CREDENTIALS` keyring; use a throwaway local key and retain old key IDs while encrypted activity records still exist.

- Apply the feature migration and regenerate Prisma types:

```bash
yarn prisma migrate deploy
yarn prisma generate
```

- Start the web app using the repository's local development command and set the `booking-attachments` row in `Feature` to enabled for the local instance. The migration seeds it disabled. Keep the bucket private and use synthetic documents in local runs.
- Tasker handlers are registered in `packages/features/tasker/tasks/index.ts`: `processBookingAttachmentLink` retrieves links and `expireBookingAttachments` removes expired stages and booking files. A stage schedules the hourly cleanup task; the task reschedules itself after each run.

## Validate the core attendee flow

1. Create an event type with one required Attachments question, max 3 files, links enabled, then open its public booking page.
2. Upload one supported file and submit a reachable share link. Complete a booking, including a paid or host-confirmation variant.
3. Confirm booking creation succeeds independently of remote retrieval. The booking page lists the files with `F-<number>`, name, size, content type, contributor, and current retrieval status.
4. Download the uploaded file and compare its SHA-256 digest with the original. The bytes must match exactly.
5. Force the link downloader to return an error, redirect to a disallowed address, exceed the size limit, and time out. In each case the booking succeeds and the file shows a sanitized retrieval failure.

## Validate permissions and lifecycle

1. Open the booking link as its attendee and as an assigned host; both can list and retrieve the booking's files.
2. Try a different booking link and an unrelated signed-in user. Neither can list or retrieve a known `F-<number>`.
3. As attendee, add, replace, and remove files before start time. Confirm replacement retains its reference. Try again at/after start time and confirm the attendee mutation is rejected.
4. Reuse a prior file number from a booking with the same attendee email. Confirm a new file reference is created; try with a different email and confirm no source metadata is disclosed.
5. Create a seated booking with two attendees and confirm each can submit up to the question limit and hosts see contributor identity across the shared booking.
6. Add event resources, make a booking, then remove a resource from the event type. Confirm existing booking copies remain and a later booking does not receive the removed resource.
7. As an instance administrator who is not a host or participant, inspect storage totals/metadata and delete a file. Confirm no file-content route is available through the admin operation.
8. Exercise retention task cases for completed, cancelled, rejected, and rescheduled bookings. Confirm expiry is recomputed and deletion is idempotent. Leave an unclaimed stage and confirm it is removed within 24 hours.

## Validate communications and regression

- Check initial attendee and host email, reschedule email, calendar description, and booking-created/rescheduled/attachment-changed webhook payloads. Emails list reference, name, size, and booking-scoped links; calendar text lists reference and name; webhook metadata includes content type.
- Run the focused file validation unit test:

```bash
TZ=UTC yarn test packages/features/bookings/attachments/config.test.ts
```

- No booking attachment integration or Playwright coverage is included. Use the manual checks above and the repository type check when validating a local deployment.

Expected outcome: supported bytes round-trip unchanged; invalid files/links are rejected clearly; link retrieval failures do not fail booking creation; all file content routes enforce participant/host access; administrator listing never returns file content; and cleanup/notification state follows the spec.
