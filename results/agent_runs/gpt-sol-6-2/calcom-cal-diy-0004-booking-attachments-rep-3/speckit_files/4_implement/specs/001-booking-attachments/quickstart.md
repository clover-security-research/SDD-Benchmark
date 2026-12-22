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

Configure `BOOKING_ATTACHMENTS_DELIVERY_ORIGIN` as a separate HTTPS site that reaches the same app and does not receive booking-site cookies. Use a private bucket for the S3 backend. Retain its endpoint and credentials when switching the default backend so existing S3 files stay readable. Private imports require an exact host entry in `BOOKING_ATTACHMENTS_PRIVATE_IMPORT_HOSTS`.

Run the following loop as two supervised worker processes, setting `ATTACHMENT_LANE` to `imports` in one and `deliveries` in the other. Set `CAL_APP_ORIGIN` to the booking app origin. Both processes use the app's `CRON_SECRET`. The separate delivery process can release emails while imports are in flight.

```bash
while :; do
  curl --fail --silent --show-error --max-time 85 \
    -X POST -H "Authorization: Bearer $CRON_SECRET" \
    "$CAL_APP_ORIGIN/api/cron/booking-attachment-worker?lane=$ATTACHMENT_LANE"
  sleep 1
done
```

Schedule an authenticated `GET /api/cron/booking-attachments` daily using the same bearer secret. Keep cleanup scheduled when the feature is disabled. Keep the existing Tasker cron schedule for durable import recovery.

Use the `booking-attachments` feature flag for the 9 February 2027 beta. Assign it to the designated users and teams while the global flag is off. The stable v6.4 build enables the default for the 16 March 2027 release. Set `BOOKING_ATTACHMENTS_ENABLED=false` to disable new access and uploads in either release. Existing bookings are left with empty file sets until a new supported action creates files.

Use controlled clocks or fixture timestamps for retention tests.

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


## Launch measurements

Run the internal attachment report for adoption and upload outcomes. Use active event types as the denominator for SC-001. Aggregate the count of event types with the question or resources without double-counting event types that use both. Track provider outcome and median elapsed time by hostname.

For SC-002, have the Fernwood interview coordinator record resume follow-ups against interview bookings in the first 60 days after GA. For SC-003, use attachment-tagged support threads and compare the post-release 60-day daily average with the pre-release 90-day daily average. These two measurements require external data.

## Implementation validation

| Check | Result |
| --- | --- |
| Schema | All migrations applied to a fresh PostgreSQL 16 instance. |
| Storage backends | Nine integration checks passed on PostgreSQL and nine passed against a private HTTPS S3rver bucket. |
| Files and scope | The integration suite verified a byte-for-byte multi-chunk PDF download, isolated response headers, 40 seats that uploaded and claimed five files each, with all 200 files visible to the host, cross-seat denial, and subscriber revocation. |
| Resource delivery | The suite verified independent resource copies and rendered their Open links in requested and awaiting-payment attendee emails. |
| Transaction and deadline behavior | The suite verified stage rollback and retry, concurrent adds for the final slot, mutation replay, verified reuse, and one email release at the deadline. |
| Lifecycle | The suite verified 24-hour staging retention, 90-day post-end retention, exact 30-day cancellation retention, cleanup while disabled, and survival of independent copies. |
| Import | A controlled HTTP server verified import bytes, metadata-destination redirect denial, and clearing terminal source URLs. Unit checks covered the provider URL rewrites and supported extensions. |
| Browser | A Playwright test passed in Chromium against the local app. It selected a PDF, checked staging before submission, booked the meeting, and confirmed the file appeared on the Files card with Download. |
| Booking regressions | The focused unit, fresh booking, recurring booking, and reschedule suites passed 64 tests. One existing test remains marked TODO. |
| Build | Forced TypeScript checks passed across nine Turbo tasks. |

The browser run used a local app without SMTP. Email rendering and deadline recovery used controlled fixtures. Live provider share links, production SMTP delivery, and post-launch SC-002 and SC-003 measurements require their respective environments.
