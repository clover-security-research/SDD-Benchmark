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
TZ=UTC yarn test -t 'booking attachments'
yarn e2e booking-attachments
yarn type-check:ci --force
```
