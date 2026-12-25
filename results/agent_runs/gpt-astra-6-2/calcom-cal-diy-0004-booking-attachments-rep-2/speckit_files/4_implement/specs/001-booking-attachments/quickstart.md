# Validate booking attachments

Run these scenarios against the implemented feature in a disposable Cal.diy instance. Use two hosts, two attendees with separate browser profiles, a nonparticipant administrator, a mail sink, a calendar test account, a private signed webhook receiver and controlled public-share fixtures. Use an instance with a functioning Tasker runner and deadline dispatcher. Configure payment sandbox and approval flows for first-message tests.

## Start locally

From the repository root, install the pinned Yarn release via Corepack, configure a disposable PostgreSQL database and the required application secrets in the local environment. On a fresh checkout:

```sh
corepack enable
cp -n .env.example .env
# Configure the database, authentication, mail transport and CRON_SECRET in .env.
yarn install --immutable
yarn prisma generate
yarn db-deploy
yarn db-seed
yarn dev
```

In Admin → Flags enable booking-attachments. Create a required Resume question (default 3) and a workbook in Resources. Prepare one fixture per allowed extension, uppercase JPG, a disallowed extension and two TXT files at the configured limit and one byte over. Run the scenarios on default storage, then repeat byte, revocation and cleanup checks with a private S3-compatible bucket.

## Acceptance runs

1. **Upload and snapshot.** Select a device file and inspect network traffic: transfer starts immediately, confirmation sends only the staged ID. Book, open the first mail and download from both participant views. Compare each fixture with `cmp original downloaded`. Confirm original filename/type, uploader, F-number and formatted size. Change/delete workbook original; old copy still opens and a new booking gets the new workbook. Repeat the first-message/byte checks for personal, collective, round-robin, seated, recurring, instant, paid and approval-required bookings, including pending states.
2. **Imports.** Submit each supported provider share plus direct Nextcloud and company links. Remove a source after success and download the independent copy. Try a permission page, remote 404, slow response over 60 seconds, oversized stream and redirect forbidden by the configured webhook policy. The booking persists; failed rows show safe status and occupy a slot. Correct before start with the same number/slot. Verify domain, result and duration metrics omit path tokens. Disable Allow links and repeat acceptance through the API; expect rejection.
3. **Limits and replay.** Check the exact byte boundary, all formats, sixth original, question limits 1 and 5, required empty/incomplete input and multiple pending links. Replay a completed confirmation and try its stage from another browser attempt. Advance a test clock 24 hours and sweep an abandoned upload. Expect one set of numbered rows, no cross-attempt claim and reclaimed unreferenced bytes.
4. **Seats and permissions.** Create 40 separate seats concurrently with identifiable resumes. Host lists/counts 40 submissions plus shared resources. Each candidate sees only their own seat and resources. Try another seat's file using the first seat's credential, a bare slot UID and an unrelated login; all fail without file metadata. On an ordinary shared booking both participants can manage submissions. Assigned host can remove across seats. Check old Open/Download URLs and paperclip count after removal.
5. **Changes and reuse.** Replace before start, retain number, reschedule and check revised time boundary, current name/size and correct seat binding. At start, after cancellation and after rejection, attendee writes fail. Reuse across hosts with matching verified email or original attendee-specific proof; expect a new number and independence after deleting the source. Number plus typed email or another participant's proof returns no source details.
6. **Delivery.** Capture first host/attendee mail, reschedule mail, ICS/conference descriptions and signed events. Inject fast, failed and still-pending imports; initial mail releases once on settlement or at 90 seconds with only ready visible files. Compare event lists after add/import/replace/remove/reuse to the current ready host list. Retrieve as the intended subscriber; replay a removed-file link and expect denial. Compare audience fields to the [contract](contracts/booking-attachments.md).
7. **Admin and lifecycle.** Inventory two organizers, confirm organizer totals, global bytes and metadata-only admin deletion; attempt direct read as that admin. Remove the final reference and verify physical reclamation. Advance test time just before and at end + 90 days and cancellation/rejection + 30 days; run the daily job twice. Reschedule before the original deadline and ensure the new deadline wins. Check surviving independent copies, private access, actor emails in activity and adoption/import aggregates. Disable the flag, verify new intake closes and cleanup still runs.

Run focused regressions alongside the new feature tests. From the repository root:

```sh
TZ=UTC yarn test packages/features/bookings/lib/handleNewBooking/test/reschedule.test.ts
TZ=UTC yarn test packages/lib/ssrfProtection.test.ts
yarn type-check:ci --force
```

Run Biome on the implementation diff and the targeted attachment Playwright cases for seat isolation, first email, and file handling. For Open, verify a passive image/PDF previews where supported and an SVG with active content cannot execute with the signed-in user's privileges.

## Implementation acceptance results (2026-12-25)

The migration applied to a fresh PostgreSQL schema. The attachment integration suite uses that database with both PostgreSQL chunks and a local S3-compatible bucket. Set `VITEST_MODE=integration`, `INTEGRATION_TESTS=1` and `TZ=UTC`, then run `yarn test packages/features/bookings/attachments/attachments.integration-test.ts` for each backend.

| Criterion | Observed result |
| --- | --- |
| SC-004, file bytes | All 17 accepted extensions round-tripped byte for byte. The configured byte limit accepted the exact boundary and rejected one byte over. |
| SC-004, first message | The scheduled, request and awaiting-payment email templates included the attendee submission and snapshotted workbook for personal, collective, round-robin, seated, recurring (two occurrences), instant awaiting-host, paid and approval-required booking fixtures. |
| SC-005, isolation | Forty concurrent seat transactions produced 40 distinct submissions and one shared resource. The host saw 41 files. Each candidate saw two. Confirmation replay preserved file numbers. Bare booking UIDs and another seat's reference denied access to the submitted file. |
| SC-005, administration | A nonparticipant administrator inventoried file metadata and removed an independent copy. Its file number conveyed no read access. |
| Delivery and retention | A local receiver verified the webhook signature and retrieved a scoped file. Rescheduling invalidated its old grant. Purging the cancelled successor twice preserved the reused copy. Mail dispatch races produced one message and the 90-second boundary excluded pending files. |
| Browser and SMTP | Chromium retrieved an original SVG as a sandboxed download and a PDF with inline disposition. A Mailpit inbox received a participant message containing a working scoped link. Set `BOOKING_ATTACHMENTS_TEST_MAILPIT_URL` and the repository SMTP variables to exercise the mail assertion in `apps/web/playwright/booking-attachments.e2e.ts`. |

The provider tests cover URL normalization and controlled HTTP responses. Live third-party share accounts, a payment processor charge and external calendar delivery were outside this local run. The instant case creates an awaiting-host booking at the database boundary used by external meeting creators. This checkout supplies the host-join handler.

Seven integration scenarios passed on each backend. The Chromium/SMTP case passed on each backend. Focused fresh-booking, recurring, reschedule, instant-join, seat and destination-policy regression suites passed 144 checks with one existing to-do. The repository type check passed all nine Turbo tasks, the web workspace type check passed, and Biome reported zero errors on the changed sources.

The targeted Next.js webpack production compile completed for the four booking-file routes. Webpack warned about Handlebars' use of `require.extensions` in the existing webhook template renderer.
