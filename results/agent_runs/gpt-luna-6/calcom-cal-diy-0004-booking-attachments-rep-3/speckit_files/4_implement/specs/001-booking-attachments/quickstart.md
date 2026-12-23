# Quickstart: Booking Attachments Validation

This guide lists implementation-phase validation scenarios. It does not create or run tests in the planning step.

## Prerequisites

- Local Cal.diy environment configured according to the repository development guide, with PostgreSQL and a private S3-compatible test bucket/endpoint available.
- Feature migration applied and Prisma client generated.
- Worker/tasker process available for remote-link retrieval and retention jobs.
- Browser with access to the local application and a test event organizer/attendee.

## Configure and run

1. Configure `BOOKING_FILES_S3_ENDPOINT`, `BOOKING_FILES_S3_BUCKET`, `BOOKING_FILES_S3_ACCESS_KEY_ID`, and `BOOKING_FILES_S3_SECRET_ACCESS_KEY` using the deployment's secret/config mechanism. Set `BOOKING_FILES_S3_REGION` if the endpoint requires a non-default region and `BOOKING_FILES_MAX_SIZE_BYTES` for the instance upload limit (default 25 MiB, maximum 250 MiB). Keep the bucket private and use a test bucket.
2. Run the repository's Prisma migration and generation commands for the added models.
3. Start the web application and tasker worker using the existing local development workflow.
4. Create an event type with an optional or required attachment question, a chosen limit, and links enabled. Add an event resource as the event owner.
   Uploads are staged when selected; booking confirmation can finish while the transfer is active. Drive, Dropbox, OneDrive, Box, and direct download links are fetched asynchronously after booking.
5. Run focused unit/database integration tests for file validation, booking authorization, per-seat limits, reuse email matching, state transitions, resource copies, remote retrieval, webhook payload, and cleanup. Use the existing Vitest patterns in the affected feature packages.
6. Run a browser scenario through event setup, booking, file list, and host detail UI using the repository Playwright setup.

## Validation scenarios and expected outcomes

- Upload a valid small PDF and an allowed image. Both preserve the original checksum and name, receive unique `F-<number>` values, and appear in the attendee and host Files areas.
- Try an unsupported extension, an over-limit file, and a file beyond the question count. Each is rejected with an actionable message; valid files from the same selection remain available.
- Confirm while an upload is still active. Booking completes without waiting; a successful transfer later appears ready on that booking. An unclaimed upload is removed after 24 hours.
- Configure a required question and confirm with no upload intent. Confirmation is blocked. With an upload intent, confirmation succeeds even while bytes are transferring.
- Submit a valid direct-download link and sharing links from Drive, Dropbox, OneDrive and Box. Verify fetched contents/checksum and provider filename. Submit an unreachable link and an unsafe/redirect-to-private URL; booking still completes for a failed retrieval, unsafe destinations are blocked, and safe failure details are shown.
- Open/download from the booking link and as an assigned signed-in host. Try with only a file number, an unrelated booking capability, and an unauthorized user; each access is denied without exposing whether the file exists.
- On a seated booking, upload to two attendee seats and exceed one attendee's limit. The other attendee can still upload, the host sees all files with correct uploader snapshots, and enforcement is per seat.
- Replace a file before start and verify its number is unchanged. Remove a file after start as attendee and verify denial. Reuse a prior file with matching email and verify a new number; repeat with a different email and verify no copy.
- Add five event resources and reject a sixth. Create a booking and verify resources appear only after booking, have independent booking copies/numbers, and remain on existing bookings after source removal.
- Inspect attendee/host email, calendar text and booking-created/rescheduled/file-changed webhook payloads. Emails contain number/name/size/link, calendar contains number/name only, webhooks contain number/name/size/content type/attendee link, and neither calendar nor conferencing contains bytes.
- In the admin storage view, inspect organizer totals and metadata, delete a file, and verify totals update. Confirm admin response and routes cannot open or download content.
- Advance time in tests and run cleanup: staged content expires at 24 hours, active booking files at 90 days after end, and canceled/rejected files at 30 days after status change. Event resources remain until owner removal.

For model fields and relationships see [data-model.md](data-model.md); for API and webhook details see [contracts/booking-files-api.md](contracts/booking-files-api.md) and [contracts/booking-file-webhooks.md](contracts/booking-file-webhooks.md).
