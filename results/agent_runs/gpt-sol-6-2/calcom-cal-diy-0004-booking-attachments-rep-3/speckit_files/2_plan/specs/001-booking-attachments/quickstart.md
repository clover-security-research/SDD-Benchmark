# Booking Attachments Validation Guide

Run these checks after implementation in a disposable environment. Use a local PostgreSQL database, the repository-pinned Node and Yarn toolchain, and a mail catcher. Seed an event owner, an assigned host, an unrelated user, and an unaffiliated admin. Use a separate local hostname for isolated file delivery, provision the attachment worker and authenticated daily cleanup, and enable the feature for the environment. Set the default 25 MB cap. For provider tests use controlled share links and an operator-authorized local HTTP fixture. Repeat the storage checks with a private S3-compatible test bucket.

## Start the checkout

Follow `README.md` for local environment and SMTP values. Start PostgreSQL and the mail catcher. Configure the implementation's attachment operator settings as described in the [contract](contracts/booking-attachments.md#operator-and-admin-surfaces).

```bash
yarn install --immutable
yarn prisma generate
yarn db-deploy
yarn db-seed
yarn dev
```

Start the worker alongside the web server using the command supplied by implementation. Use the existing Tasker cron endpoint to verify recovery and the attachment cleanup handler to verify daily retention. Use controlled clocks or fixture timestamps for time-based cases.

## Acceptance checks

| Scenario | Procedure and expected result |
| --- | --- |
| Staging and required answers | Create a required Attachments question with max three. Select a PDF and observe the upload before form submit. Submit a missing answer, a disallowed extension, an oversized file, and a fourth file. Each invalid submission gets a correction. Abort a booking write and retry with its same stage. Replay the committed request and check it creates one numbered attachment. Expired and unrelated attempt refs are rejected. |
| Import and deadline | Submit one direct-download link for each supported provider and an ordinary authorized fixture URL. Verify remote filename/media type and stored bytes. Submit controlled permission-denied, oversize, disallowed-redirect, and delayed responses. Booking succeeds and failed entries hold slots with safe summaries. Verify mail release on terminal imports or at 90 seconds. Verify a late ready import appears in the live view and change webhook, and deletion during import prevents later publication. |
| Supported bytes | Upload a small sample of every FR-002 extension. Compare the original and Download SHA-256 hashes and check the filename. Open PDF and common images where supported. Open an SVG from the isolated origin and verify booking cookies are absent and sandbox headers are present. Verify HEIC can be downloaded. |
| Resources and booking variants | Publish five resources. Book personal, collective, round-robin, recurring, paid and requires-confirmation events. Check there are five separately numbered copies on the Files card and in the first attendee email for each booking or occurrence. Change or remove an original and verify only new bookings receive the new set. |
| Seats and permissions | Create a 40-seat session and fill each seat with five files. Verify a host sees 200 submissions plus any resources. Each seat can see its five and shared resources. Verify unrelated account, unrelated seat link, bare number and unaffiliated admin fail to Open and Download. Verify public event configuration has no resource files. |
| Mutations and reuse | Before start add, replace and remove as an attendee. Race two adds for a single slot and verify only one commits. Force a replacement failure and verify the original still opens. Verify a successful replacement keeps its number. Reuse on another host's booking with an email challenge and check a new number and identical bytes. Try a typed email alone and a reused grant. Verify at-start rejection and host removal after start. |
| Reschedule and delivery | Reschedule a regular booking and a seat with files. Verify participant access, stable numbers and new cutoff times. Inspect emails, shared calendar and conference descriptions, and signed webhook capture. Verify no private metadata in shared descriptions, scoped Open URLs, and correct ready arrays after add/replace/remove/reuse/import. Verify a subscriber without file scope cannot access files. |
| Cleanup and rollout | Exercise exact 24-hour staging, 90-day post-end and 30-day post-status boundaries with fixtures. Check admin user and instance counters, allowed cleanup columns, physical reclamation, revoked old links, and survival of independent copies. Check default beta off, selected beta on, GA default on and explicit off. Verify an old booking has an empty Files result. |
| Audit and reporting | Check add/replace/remove/reuse audit entries record actor email. Verify event types with question or resources, bookings with files, and resource downloads are counted. Import timings support median duration and success by domain. Check logs omit full URLs and access credentials. SC-002 and SC-003 require follow-up and support data after launch. |

## Automated checks

Use the proposed file name filters for the feature tests once they are added. The booking scenario suites and seat suite are existing regression coverage.

```bash
yarn test booking-attachments
VITEST_MODE=integration yarn test booking-attachments
yarn test packages/features/bookings/lib/handleNewBooking/test/fresh-booking.test.ts
yarn test packages/features/bookings/lib/handleNewBooking/test/reschedule.test.ts
yarn test packages/features/bookings/lib/service/RecurringBookingService.test.ts
yarn e2e apps/web/playwright/booking-attachments.e2e.ts
yarn e2e apps/web/playwright/booking-seats.e2e.ts
yarn type-check:ci --force
```

Acceptance requires green targeted suites, successful checks on both storage backends, and the seated isolation and byte-for-byte results from SC-004 and SC-005.
