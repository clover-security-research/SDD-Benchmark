# Validate booking attachments

Run after implementation in a disposable checkout and database. Use the checked-in Yarn version, Docker Compose, two host accounts, two attendee inboxes, an unrelated admin, local mail capture, a calendar test integration, a signed webhook receiver and a controlled HTTP file origin. Start with the database storage default.

```sh
corepack enable
yarn install --immutable
yarn dx
```

Open localhost:3000 and enable booking-attachments in Settings → Admin → Flags. Configure a future personal event with a required résumé (max one, links off), an optional link question and one owner resource. Prepare small fixture files for every FR-002 extension, including uppercase names, signed PDF and SVG. Prepare one exactly at the configured byte limit and one a byte larger.

| Exercise | Expected observation |
|---|---|
| Inspect the anonymous form and public event response. Select a PDF, interrupt, retry, then confirm twice. Try another browser's staged handle and a 24-hour-old handle. | Resources stay private. Only a completed stage from the same submission is claimed once. Missing required files, excessive count, size and forbidden links get field-specific messages. Exact limit succeeds. |
| Download each supported fixture and compare with the original using `cmp original downloaded`. Open PDF and SVG, and download HEIC on a browser without a viewer. | Original bytes and names survive. Supported formats open in a new tab. Active file content cannot use the booking session. |
| Book with a share link from each supported provider and an ordinary Nextcloud/company URL. Exercise a redirect allowed by the instance, a disallowed redirect, 404, slow response and oversized chunked response. Delete a successful remote original. | Local copy remains readable. Failures leave a valid booking with sanitized detail and no Open action. Correct and retry before start. Imports stop within 60 seconds. Logs omit private URL components. |
| Book a paid or pending-approval resource-only event. Inspect its first email. Change the original, then book again. Repeat with recurring, round-robin, collective and available instant-booking paths. | First recipient can open the booked version. Only subsequent bookings receive the edit. Each occurrence has distinct numbers and retention. |
| Book two seats and fill five slots per seat on one question. Submit concurrent sixth-file attempts, then replace and remove a file. | Audience notice precedes submission. Both seat links show the same collection and correct contributors. Resources appear once. Count limits survive concurrency. Replacement retains number, removal revokes both byte actions. |
| Reuse a file across hosts. Attempt with a different mailbox, missing number and expired or replayed proof. Change the source after a successful reuse. | No existence signal or bytes for unauthorized attempts. Verified match creates an independent numbered copy in the destination allowance. |
| Inspect paperclip, details, emails, calendar and signed events. Reschedule, add a late import, then remove the last file. Delay import processing past the mail deadline. | Assigned hosts have access. Reschedule retains numbers. Email delivers when settled or at the 90-second deadline. Signed payloads contain the ready set, ending with an empty list. Verify activity actor separately from contributor. |
| At exact start try an attendee edit. Move start into the future, retry on the current link, then cancel or reject. Advance the test clock and run the daily cleanup job twice. | Current start governs edits, cancellation/rejection closes them. Normal files expire at end + 90 days, terminated files at action + 30 days. Independent copies and event originals survive. |
| Open the organizer Storage panel as admin. Try reading with admin session only, an unrelated booking link, an unrelated signed-in account and a number alone. Delete a listed row. | All unauthorized reads fail. Only scoped metadata appears. Deletion revokes access, updates usage and leaves other copies available. |

Repeat storage and access exercises with a private S3-compatible test bucket, including a failed object write/delete and a worker restart. Check for duplicate notices, orphan reclamation and consistent counts. Inspect metrics for adoption, resource downloads, stored bytes, import outcomes by domain and download duration. Compare with [contract projections](contracts/attachments.md) and [lifecycle rules](data-model.md).

From the repository root, run focused tests using the implemented suite names and then type-check. The browser command assumes the new suite uses “booking-attachments” in its filename.

```sh
ATTACHMENT_INTEGRATION_DB=1 TZ=UTC yarn vitest run packages/features/bookings/attachments packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.test.ts
yarn playwright test '/booking-attachments(-admin)?\.spec\.ts$' --project=@calcom/web --workers=1
yarn type-check:ci --force
```

## Release and measurement

On 9 February 2027, enable the operational flag for the design-partner cohort through Admin → Flags. On 16 March 2027, ship the v6.4 default for new installs and retain explicit operator, user and team choices on upgrades. A pause stops intake while retained files remain readable and eligible for cleanup.

At GA + 60 days, divide distinct active event types with an attachment question or a resource by all active event types (target ≥20%). For Fernwood, divide interview bookings followed by a recruiter résumé request within 24 hours by all Fernwood interview bookings (target <5%, baseline 31%). Compare attachment-tagged threads per day over those 60 days with 212/90 threads per day before release (target ≥70% reduction). Record numerator, denominator and observation window for each measure.

## Implementation verification

The local acceptance run used PostgreSQL, a private S3-compatible test bucket and Chromium against the running Next.js application. Service tests used recorded mail payloads and a controlled HTTP origin. Cloud provider share-link normalization and calendar adapters were exercised with fixtures.

| Check | Observed result |
|---|---|
| SC-004, file transfer | Every supported extension round-tripped byte-for-byte through the scoped HTTP endpoint. A 26,214,400-byte file succeeded at the default limit and the next byte produced HTTP 413. |
| SC-004, recruiter | A signed-in recruiter located the submitted résumé in the booking details sheet and opened the original bytes. |
| SC-004, coaching client | The captured first email contained the resource link. Resolving it in the recipient's booking scope returned the original workbook contents. |
| SC-005, authorization | Number-only requests, unrelated booking links and an unrelated administrator session returned no content. Administrative deletion preserved the separately numbered copy. |
| Recovery and lifecycle | An expired work lease was reclaimed. A failed S3 write and an interrupted delete were recovered. PostgreSQL tests covered recurring and seat allocations, concurrent confirmation, resource-only payment and approval states, split and whole reschedules, retention and single-use mailbox redemption. |

The migration was applied to a second database created from the pre-feature Prisma schema. A subsequent Prisma schema diff reported no differences. The focused database run passed 65 tests and skipped the S3-only failure injection. The private S3 run passed all 66 tests. The existing calendar, webhook, booking and reschedule regression suites passed 96 tests with one existing TODO.

All three Chromium scenarios passed against each storage configuration. The forced monorepo type-check and Biome checks passed. Next.js produced a production build of the attachment routes and the regular and recurring booking endpoints.
