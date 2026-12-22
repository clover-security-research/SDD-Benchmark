# Booking attachments validation

Run this guide after implementation. Use a disposable PostgreSQL database, the repository's Node and Yarn toolchain, test email capture, a controlled HTTP fixture and a test webhook receiver. Prepare separate organizer, assigned host, administrator-only and attendee identities, including two attendees with different seat links. Use the built-in backend first and repeat the storage cases with a private S3-compatible test bucket.

## Start locally

Follow the repository [local setup](../../README.md), configure local database and auth secrets in the environment, then run from the repository root:

```bash
yarn install
yarn db-deploy
yarn prisma generate
yarn db-seed
yarn dev
```

Enable the attachment flag for test organizers and start the configured task runner so imports, deadline-based email release and retry work are active. Use fixture links with short and long responses, redirects, access denial and controlled provider test shares. Configure a secret for the test webhook subscription and opt in to attachment access. See the [interface contract](contracts/booking-attachments.md) and [lifecycle rules](data-model.md).

## Validate checkout and file lifecycle

1. On a personal event, make Attachments required and leave the default three-file limit. Select a valid PDF and confirm transfer starts immediately. Submit and check the Files card and host details for its available F-number and correct metadata. Check that empty, zero-byte, unsupported, oversized and fourth-file inputs are rejected, then correct them and submit.
2. Repeat with collective, round-robin, first and subsequent seat, recurring, paid and confirmation-required bookings. Verify successful writes attach each file and forced booking failure leaves a claim retryable with no attached file. Retry a successful request and race two claims of one upload. Verify unique file numbers and that duplicate or stale claims cannot create extra files. Confirm each recurring occurrence has independently numbered copies.
3. Seat 40 attendees with five files each. Verify the host sees 200 submissions and the attendee links each see five submissions plus shared resources. Attempt a cross-seat and cross-booking metadata and content read; expect denial. Concurrently add at the allowance boundary and confirm at most one successful write.
4. On a booking without an Attachments question, publish five resources and reject a sixth. Book both paid and confirmation-required events, and verify resource files and attribution immediately and in first email. Remove a resource and create a new booking. Only the prior booking still has that copy.
5. As an attendee before the start, add, replace and remove a submission. Compare hashes before and after replacement and check the original F-number. Force a failed replacement and confirm the previous bytes still open. Advance past start time to confirm attendee edits are denied. Verify the owner and assigned host can remove files.
6. Verify a target attendee's email and reuse their available file across hosts. Compare source and copy hashes and check for a distinct new number. Submit without verification, with a different verified email, and with removed and expired numbers. Confirm a generic unavailable response for unavailable reuse sources.
7. Download fixtures for every supported extension and compare their hashes to the originals. Check safe previews in a supported browser and ensure SVG uses a download disposition even through Open.

## Validate imports and communications

1. Import a share link from each supported provider and an approved direct URL, including a redirect. Revoke a successful share and verify the copied bytes remain available. Test a configured internal fixture service and ensure only policy-approved destinations are reachable. Verify exceeding the size limit, exceeding 60 seconds and source access denial produce safe failed rows and preserve bookings. Retry a failed row and confirm its number is stable.
2. Check the first email waits for a fast import, includes resources, and releases within 90 seconds when a job remains pending. Use a controlled delayed worker for the latter case. Complete the import and verify the Files card and subsequent signed change event. Verify booking creation, reschedule and each attachment change webhook, including removal and failed completion. Confirm subscriber links cannot retrieve another file and that revoked subscriptions lose access.
3. Reschedule regular and seated bookings and inspect file numbers, seat visibility and revised expiry. Check recipient emails for number, name, size and a working scoped Open link, and shared calendar/conferencing descriptions for audience-safe numbers and names. Include a seated merge with different resource snapshots.

## Validate operations and rollout

1. As admin only, view an organizer's Storage and instance totals. Compare inventory and logical bytes with test bookings. Confirm that the same administrator is denied content access and can delete a row. Verify the last-reference purge reclaims storage while a resource or reuse copy still referenced elsewhere remains available.
2. In the disposable database, age unclaimed stages beyond 24 hours, completed bookings beyond 90 days after end and cancelled/rejected bookings beyond 30 days after transition. Invoke the scheduled cleanup worker with test cron credentials and rerun to check idempotency. Verify expiry and storage reclamation, including retry after storage deletion failure. Active originals and unexpired files remain available.
3. Compare flag-off and design-partner flag-on bookings and inspect an older booking without attachment records. Verify audit events carry actor emails and reporting records configuration adoption, bookings with files, downloads, import success rates and median duration by redacted source domain. After GA, assess adoption, Fernwood follow-up email rate and equivalent daily support thread rates against the spec's 60-day success criteria.

## Focused automated checks

```bash
TZ=UTC yarn test booking-attachments
TZ=UTC yarn test handleNewBooking
yarn type-check:ci --force
```

Use Biome on changed source files and run the attachment-focused Playwright specs with the repository's targeted Playwright command once those specs exist. The manual scenarios above also cover environments where live provider shares and email capture are unavailable to CI.

## Attachment configuration

Enable the registered `booking-attachments` flag for design-partner users or teams on 9 February 2027. The stable Cal.diy 6.4 release on 16 March 2027 enables the feature by default. Use `BOOKING_ATTACHMENTS_GA_RELEASE=6.4` to test the GA default in a development checkout. Explicit user, team and instance assignments remain available.

PostgreSQL stores file bytes by default. To use S3-compatible storage, set `BOOKING_ATTACHMENT_STORAGE=s3`, `BOOKING_ATTACHMENT_S3_BUCKET` and, where applicable, `BOOKING_ATTACHMENT_S3_ENDPOINT` and `BOOKING_ATTACHMENT_S3_REGION`. Supply credentials through the AWS SDK credential chain. Keep the bucket private and retain the endpoint, bucket and credentials for existing files when switching new writes back to PostgreSQL.

`BOOKING_ATTACHMENT_MAX_BYTES` defaults to 25,000,000. Configure imports from internal services with `BOOKING_ATTACHMENT_INTERNAL_SOURCES`, a JSON object mapping exact HTTPS origins to arrays of permitted IP addresses. The service must have a TLS certificate for its hostname. Use `CALENDSO_ENCRYPTION_KEY` for protected link imports and email verification.

Select **Booking attachments changed** on a webhook subscription with explicit booking scope and a signing secret to opt in to attachment delivery. This grants access to scoped attachment links in signed booking-created, rescheduled and attachment-change notifications.

Run the database-backed checks with `VITEST_MODE=integration TZ=UTC yarn test booking-attachments`. To exercise the optional backend, point `BOOKING_ATTACHMENTS_S3_TEST_ENDPOINT` at a disposable S3 emulator that permits bucket creation using test credentials.
