# Research: Booking Attachments

Phase 0 output for [plan.md](./plan.md). Findings come from reading this repository, plus public documentation where linked. Nothing here has been prototyped. Items that must be proven during delivery are collected in [Open verifications](#open-verifications).

## 1. Where the code lives

- **Decision**: A new vertical slice, `packages/features/booking-attachments/` (repositories, services, storage, DI). Web UI goes in `apps/web/modules/booking-attachments/`, HTTP routes in `apps/web/app/api/booking-files/`, and host and admin operations in the existing tRPC routers.
- **Rationale**: Matches `architecture-vertical-slices` and `architecture-features-modules`. App Router handlers give direct access to the request stream.
- **Alternatives considered**: Adding to `packages/features/bookings` (already very large; `RegularBookingService.ts` is about 2,700 lines). `pages/api` routes (body parsing must be switched off per route, and new routes in the repo use `app/api`).

## 2. Storing bytes

- **Decision**: Each file's content is an immutable `StoredFile` made of ordered chunks of at most 4 MiB. A chunk is either a Postgres `Bytes` row or one S3 object, depending on `BOOKING_FILES_STORAGE` when it was written. The backend is recorded per file, so changing the setting doesn't strand older files.
- **Rationale**: One layout serves both backends. Memory use is bounded by the chunk size even if an operator raises the limit. Every S3 `PUT` has a known length. Chunks also match the upload protocol in §3.
- **Alternatives considered**: One `Bytes` value per file (whole file in memory for each read and write). Base64 text, as avatars use (a third larger). S3 multipart upload (parts must be at least 5 MB, which conflicts with §3). Presigned S3 URLs (the spec requires files to be served by the web app itself).

## 3. Upload protocol

- **Decision**: Raw request bodies, sent in parts of at most 4 MiB to `/api/booking-files/staged`. `POST` opens the upload and carries the first part; `PATCH` appends at an exact offset. Bytes are counted as they arrive, and an upload that isn't complete can't be claimed.
- **Rationale**: The repo ships `apps/web/vercel.json`, and Vercel's documented default request limit is [4.5 MB](https://vercel.com/docs/errors/FUNCTION_PAYLOAD_TOO_LARGE), so a single 25 MB request would fail there. Vercel has announced [larger bodies in beta](https://vercel.com/changelog/vercel-functions-now-support-request-bodies-up-to-20mib), but that is still under 25 MB. Streamed responses are [exempt from the response limit](https://vercel.com/docs/errors/FUNCTION_RESPONSE_PAYLOAD_TOO_LARGE). Raw bodies avoid `req.formData()`, which `parseRequestData.ts` uses without a size cap.
- **Alternatives considered**: Multipart form in one request (fails on Vercel, needs a parser or full buffering). tus protocol library (new dependency for a small need).
- **Note**: Keep `/api/booking-files` out of the `apps/web/proxy.ts` matcher so the proxy layer never buffers these bodies.

## 4. S3 access without a new dependency

- **Decision**: A small client (`PUT`, `GET`, `DELETE`) signing with AWS Signature V4 through `node:crypto` and `fetch`, behind a `FileChunkStore` interface. Path-style addressing is used when `BOOKING_FILES_S3_ENDPOINT` is set. Tests use AWS's published signing vectors.
- **Rationale**: No S3 SDK is in the repo, and new dependencies need approval. Three operations on small known-length bodies need little code.
- **Alternatives considered**: `@aws-sdk/client-s3` (sound, and can replace the client behind the same interface if maintainers approve it).

## 5. Copies of resources and reused files

- **Decision**: A copy is a new `BookingAttachment` with its own number that references the same immutable `StoredFile`. Replacing a file points its entry at a new `StoredFile`. Bytes are deleted when the last reference goes.
- **Rationale**: Five 25 MB resources would otherwise add up to 125 MB of writes to every booking, breaking SC-005 and filling Postgres. Because content is never modified, a copy is unaffected when the original is replaced or deleted, as FR-031 and FR-033 require.
- **Consequence**: Deleting one booking's copy of a resource doesn't free space while the event type or other bookings still use it. The admin screen says so and counts each distinct content once.
- **Safety rule**: A new reference may be made only in a transaction that has locked an existing live reference (`FOR SHARE`). Content with no references therefore can't gain one while being deleted.
- **Alternatives considered**: Physical copies in the booking transaction (slow) or in the background (resources missing from the first email).

## 6. File numbers

- **Decision**: `F-<n>` is the attachment's autoincrement primary key. Reschedules update the row's booking; replacement keeps the row.
- **Rationale**: A Postgres sequence is instance-wide, never goes back after deletes or rollbacks, and is safe under concurrency. Gaps are acceptable.
- **Alternatives considered**: A counter row (serialises every booking). UUIDs with display numbers (two identifiers for one thing).

## 7. Claiming uploads with the booking

- **Decision**: The booking services receive attachment entries separately from `responses`. Claims, link entries, resource copies and reschedule moves run inside the transaction that creates the booking (`createBooking.ts`) or seat (`addSeatToBooking` in `createNewSeat.ts`). The first seat's `bookingSeat.create`, now run after that transaction (`RegularBookingService.ts`, about L1776), moves into it.
- **Rationale**: This is the only way to meet FR-009. Early returns (existing booking for the same attendee, spam decoy, dry run) come before the transaction, so they leave uploads claimable.
- **Single use**: A claim is a conditional update on the hashed reference. Ordinary bookings delete the staged row in the same transaction. For a recurring series, `RecurringBookingService` generates one claim key on the server and passes it to each occurrence; rows with that key are deleted once the series finishes. The client-supplied `recurringEventId` isn't trusted for this.
- **Alternatives considered**: Claiming after creation with compensation (a crash leaves a booking without its files).

## 8. Keeping upload references and links out of answers

- **Decision**: At the start of `RegularBookingService` and `RecurringBookingService`, before logging, analytics or calendar event building, attachment answers are taken out of `responses` and validated separately. Nothing is stored for the question in `Booking.responses`.
- **Rationale**: `getCalEventResponses` copies every answer into emails, calendars and webhooks, and `handleAnalyticsEvents` receives the raw body. Removing the value once is safer than filtering every output (FR-029, FR-038).
- **Alternatives considered**: Filtering in each output (easy to miss one).

## 9. Which channels enforce "required"

- **Decision**: `/api/book/event` and `/api/book/recurring-event` set a server-side `attachmentsSupported` flag in the booking metadata argument, never read from the body. Without it, the question isn't enforced and any submitted entries are refused.
- **Rationale**: API v2 and platform atoms can't upload. `creationSource` can't be used because the recurring service doesn't pass it on to each booking.
- **Alternatives considered**: Enforcing everywhere (breaks existing API v2 clients).

## 10. Access checks

- **Decision**: One `BookingAttachmentAccessService` turns a request into a grant (host, link holder, seat holder or none), and every surface uses it. A host is the booking's organizer, or a user assigned to the event type whose email is among the booking's attendees and who doesn't hold a seat on it.
- **Rationale**: `BookingAccessService` relies on a permission stub that always returns true for team events, and `bookingsProcedure` admits team admins and all collective members. Both are broader than FR-012. The seat exclusion stops a colleague who books a seat from seeing everyone's files.
- **Impersonation**: If `session.user.impersonatedBy` is set, opening and downloading are refused even when a link is supplied.
- **Same answer for every denial**: No access and no such file produce the same 404. A signed-out request without a link goes to sign-in whether or not the file exists, so host links in emails work.
- **Alternatives considered**: Fixing `BookingAccessService` (used elsewhere; changing it would alter unrelated access).

## 11. Seat links are currently exposed

- **Finding**: `getUserBooking.ts` selects every seat's `referenceUid`, and the booking page sends it to the browser. `viewer.bookings.get` also returns all `seatsReferences` to attendees. The seat link is the credential for that seat's files, so any viewer could open every seat's files.
- **Decision**: Before the feature is switched on for anyone, return only the viewer's own seat reference (all of them for hosts).
- **Alternatives considered**: A separate file credential for each seat (leaves the existing cancel and reschedule exposure in place, and the spec says the seat link is the credential).

## 12. Knowing when resources can be released

- **Decision**: Resources are released when the booking is `ACCEPTED` and the payment step is done. Add `awaitingPayment` to `Booking` (non-seated) and `BookingSeat`, set in the creation transaction from the same condition that starts payment and cleared in `handlePaymentSuccess`. Add `Payment.seatReferenceUid` to identify the seat that paid.
- **Rationale**: Status isn't enough: a host can accept an unpaid booking, and a new seat joins a session that is already accepted. `Payment` has no seat link today. The flag fails closed if payment setup fails.
- **First email after confirmation**: `handleConfirmation` sends email before it updates the status, so callers pass an explicit "being confirmed" input.
- **Alternatives considered**: Deriving it from `Payment` rows (a gap between creating the booking and the payment row would release resources early).

## 13. Stripe payments don't complete in this edition

- **Finding**: `apps/web/pages/api/integrations/stripepayment/webhook.ts` always returns 404 ("not available in community edition"). PayPal, HitPay, Alby and BTCPay do call `handlePaymentSuccess`.
- **Decision**: Release resources through `handlePaymentSuccess` for every provider, and don't add a Stripe webhook in this feature. With Stripe, resources stay withheld.
- **Rationale**: Releasing without proof of payment would break FR-034. Restoring Stripe is separate work with its own security review.
- **Action**: The PM must confirm which provider Brightline uses before beta. If it is Stripe, User Story 5's paid scenario depends on that separate work.

## 14. Rescheduling

- **Decision**:
  - **Non-seated**: move the rows to the new booking. An old link still works by following `Booking.fromReschedule`.
  - **Seat to a new session**: the replacement seat keeps the old `referenceUid`. Only that seat's files move. Resources move if the old session is now empty; otherwise the new booking gets copies.
  - **Seat to an existing session**: the seat row moves as it does today, and so do its files. The target's resources are used.
  - **Host combines two sessions**: where the same email is in both, the duplicate seat row is deleted. Its files stay under the old seat link, and an alias ties that link to the surviving seat.
  - **Old resource numbers**: a resource alias maps the old number to the matching resource on the new booking.
- **Rationale**: Emailed links keep working without giving anyone more access. Files from duplicate seats aren't merged, because booking emails are unverified and two seats with one email may be different people.
- **On the reschedule form**: the Attachments question isn't shown or enforced; files move with the booking and can be changed on the card.
- **Alternatives considered**: Copying files to the new booking (new numbers, broken links).

## 15. Fetching links safely

- **Decision**: A dedicated fetcher on `node:http` and `node:https`:
  - `http` and `https` only, no credentials in the URL, no cookies, `Accept-Encoding: identity`.
  - A custom DNS `lookup` rejects the host if any returned address isn't public unicast, and connects only to an address it checked. The connected address is checked again. DNS errors fail closed.
  - IP literals and IPv4 embedded in IPv6 (mapped, NAT64, 6to4) are normalised with the existing `ipaddr.js` before checking.
  - Redirects are followed by hand, at most 5, with every check repeated.
  - One 60-second deadline covers DNS, redirects and body. Bytes are counted as they arrive.
- **Allowed hosts**: `BOOKING_FILES_ALLOWED_INTERNAL_HOSTS` permits exact names to resolve to private, unique-local, shared or loopback addresses. Link-local and cloud metadata addresses stay blocked, including provider addresses that look public.
- **Rationale**: `ssrfProtection.ts` skips private-address checks on self-hosted installs, allows DNS failures and doesn't pin the connection, so checking and fetching could reach different addresses. Its `isPrivateIP` helper can be shared.
- **Alternatives considered**: Hardening the webhook helper (would break self-hosted webhooks to internal services). An outbound proxy (extra infrastructure for operators).

## 16. Share-link conversion

- **Decision**: One pure converter per provider. Drive file links become the `uc?export=download` form, Dropbox links get `dl=1`, Box `/s/<id>` links become `/shared/static/<id>`, and OneDrive uses the anonymous shares endpoint. A web page returned instead of a file is reported as "permission needed". Google Docs, Sheets and Slides links aren't converted.
- **Rationale**: These are the known forms, but two are uncertain. Developers report [401 responses from OneDrive's shares endpoint](https://learn.microsoft.com/en-in/answers/questions/1857874/how-to-generate-a-direct-download-link-from-the-sh) for public files, and some Box users are [refused direct links](https://support.box.com/hc/ja/community/posts/360049138494-Direct-download-link-to-a-BOX-file).
- **Action**: Test against real links from all four providers before building the UI. If OneDrive or Box can't reach 95%, SC-008 needs a product decision.
- **Alternatives considered**: Provider APIs with app credentials (each operator would have to register apps).

## 17. Background work and delayed emails

- **Decision**: A `BookingAttachmentJob` table with leases holds imports, delayed emails and calendar refreshes. Three things run due jobs: `waitUntil` from `@vercel/functions` right after booking, the Files card's polling, and a one-minute cron at `/api/cron/booking-files`. The cron also waits for jobs due within the next minute, so a 90-second deadline isn't pushed to 150.
- **Delayed emails**: If links are pending, the email becomes a job due 90 seconds after booking and is sent early when the last import ends. `BookingEmailAndSmsTaskService` already rebuilds booking emails from the database; it gains a seat variant. Host approval and payment emails use the same gate.
- **Rationale**: `/api/book/event` is a Pages route, where Next's `after()` can't be used, while `@vercel/functions` is already a dependency of `packages/features`. The existing `Task` table has no lease or early release, and its unique `(referenceUid, type)` index blocks repeat jobs because finished rows aren't cleaned up.
- **Alternatives considered**: Awaiting imports in the booking request (breaks SC-005). Trigger.dev (many self-hosted installs don't have it).

## 18. Rate limiting

- **Decision**: A Postgres sliding-window counter, updated with an atomic upsert. Source addresses are stored as keyed hashes. Limits follow FR-008, plus 1,000 uploads per 10 minutes per event type as a backstop.
- **Rationale**: `packages/lib/rateLimit.ts` does nothing without `UNKEY_ROOT_KEY` and fails open. `getIP.ts` trusts request headers, so on an install whose proxy doesn't overwrite them, a caller could invent a new source for each request. The backstop limits the damage, and the operator notes describe the proxy requirement.
- **Alternatives considered**: In-memory counters (separate per process). Redis (not required by the repo today).

## 19. Proving an email address for reuse

- **Decision**: A random 6-digit code stored as a keyed hash, bound to one booking or seat and its current email, valid for 10 minutes and 5 attempts, and used once. Success sets an `HttpOnly` cookie scoped to `/api/booking-files`, valid for 30 minutes and for that booking or seat only.
- **Rationale**: The existing email code (`verifyCodeUnAuthenticated.ts`) is derived from the email and time step, so it is reusable and not tied to a booking.
- **Limit**: Attendees who booked with only a phone number have no mailbox, so reuse isn't offered to them.
- **Alternatives considered**: Extending the existing code flow (would change sign-up behaviour).

## 20. Displaying files safely

- **Decision**: The response type comes from the extension, never from the uploader. All responses send `nosniff`, `private, no-store`, `no-referrer` and `Cross-Origin-Resource-Policy: same-origin`. Images, SVG and text also send a sandboxing CSP. PDFs send no `sandbox`, only `frame-ancestors 'none'`.
- **Rationale**: Chrome's PDF viewer has had problems under a sandbox CSP; [Jira excludes PDFs](https://support.atlassian.com/jira/kb/pdf-attachments-fail-to-load-in-chrome-on-jira-data-center/) for this reason. A PDF served as `application/pdf` with `nosniff` isn't treated as a web page.
- **Alternatives considered**: A separate file domain (stronger, but every self-hosted operator would need a second hostname, and the spec fixes the address). Cleaning SVGs (breaks byte-for-byte storage).

## 21. Emails, calendars and webhooks

- **Emails**: The send functions in `email-manager.ts` take a separate file list per recipient. Each email object receives only its own list. The list is never put on the shared `CalendarEvent`.
- **Calendars**: `CalendarEvent.sharedFiles` holds only what every guest may see (numbers and names). `getRichDescription` prints it, which covers Google, Microsoft, ICS and conferencing descriptions. Later file changes and payments queue a calendar refresh.
- **Webhooks**: `attachments` is added per subscriber, for the three triggers in FR-037 only. `platform` must be added to `getWebhooks.ts` and the subscriber DTO so instance-wide webhooks can be excluded. `sharedFiles` is stripped from every payload.
- **Rationale**: Payloads spread the calendar event, so anything on it reaches every trigger and subscriber.
- **Alternatives considered**: One list on `CalendarEvent`, filtered by consumers (one missed filter exposes other candidates' files).

## 22. Deleting on time

- **Decision**: An hourly sweep, run from the cron route, that:
  1. stamps `cancelledAt` on files whose booking is cancelled or rejected, or whose seat no longer exists;
  2. deletes files 90 days after the end time or 30 days after `cancelledAt`, whichever is first;
  3. deletes expired staged uploads, codes, counters and old metrics;
  4. deletes `StoredFile`s with no references, S3 objects first.
- **Rationale**: At least ten places cancel, reject or delete bookings, including app integrations. Checking state catches all of them. Foreign keys cascade from booking and event type, and content rows survive the cascade so S3 objects can still be found.
- **Without cron**: Expired files are refused when read, and file requests start an overdue sweep. Operators still need the cron for deletion to be reliable.
- **Direct removal**: Removing or replacing a file deletes its unreferenced bytes straight away. The sweep retries failures.
- **Alternatives considered**: Hooks in every writer (easy to miss one). Database triggers (can't delete S3 objects).

## 23. Audit history

- **Decision**: Write audit records directly through the existing audit repositories, in the same transaction as the change. Record the file number and origin, not the name.
- **Rationale**: `BookingAuditTaskerProducerService.queueTask` drops records when there is no organization or the audit flag is off, which is most of this edition. Leaving out names stops them outliving FR-041.
- **Alternatives considered**: Changing the producer's rule (would start recording every booking action everywhere).

## 24. Feature flag

- **Decision**: Seed `booking-attachments` disabled. It is on for an event type if enabled globally, or for its team or owner. The server checks it everywhere; the browser gets the result. A later migration enables it at GA.
- **Rationale**: Uses the existing `Feature`, `UserFeatures` and `TeamFeatures` tables, so design partners can be enabled one at a time.
- **Alternatives considered**: An environment variable (can't enable single partners).

## 25. Measurements

- **Decision**: `BookingFileMetricEvent` rows for resource downloads and import results (host, outcome, duration), kept 180 days. Current usage is counted from the live tables. An admin-only query reports both.
- **Rationale**: Median import time needs individual values, and attachments themselves expire. There is no general metrics store in the repo.
- **Alternatives considered**: Log lines only (many self-hosted installs don't collect them).

## 26. Smaller defaults

| Topic | Decision |
|---|---|
| Questions per event type | One Attachments question at most |
| Required question, later changes | A link holder can't remove the last usable file; failed links can always be removed |
| Failed links | Count toward the maximum until removed |
| Managed event types | Children use the parent's resources; the tab is read-only on children |
| Duplicating an event type | Its resources are referenced by the copy too |
| Missing or `application/octet-stream` declared type | Treated as "not declared", not as a disagreement |
| Pasted link at rest | Encrypted with `CALENDSO_ENCRYPTION_KEY`, erased after a successful import, never returned |
| CSV | Downloaded, not displayed (FR-016 lists plain text only) |
| Seat holder cancels the last seat | The booking is cancelled and that seat link loses access |

## Open verifications

These don't block the design, but each has a point where it must be settled.

| Check | When | If it fails |
|---|---|---|
| Real share links from all four providers | Before the link UI | Product decision on SC-008 |
| PDF display in current Chrome, Firefox and Safari | With the download route | Download PDFs instead of displaying them |
| 4 MiB parts and streamed downloads on a Vercel preview | With the upload route | Lower the part size |
| Rebuilt (delayed) emails match immediate ones | With email changes | Extend the rebuild service |
| Which payment provider Brightline uses | Before beta | Restore Stripe webhooks as separate work |

### Results so far

| Check | Result |
|---|---|
| Real share links from all four providers (T110) | **Not done.** Conversion and fetching are tested against a local server only. OneDrive and Box remain at risk for SC-008, so link entry needs a product decision before the flag is turned on |
| PDF display in Chrome, Firefox and Safari (T157) | **Not done.** Response headers are tested, but no browser was run |
| 4 MiB parts on a Vercel preview (T157) | **Not done.** No preview deployment was made |
| Rebuilt (delayed) emails match immediate ones | **Done.** They are equal for confirmed, unconfirmed, first-seat and later-seat bookings (`BookingAttachmentDelayedEmail.integration-test.ts`). The seat's own title, notes and answers had to be added to the rebuild |
| Confirmation time with two finished uploads (SC-005) | **Done at the service level.** Median of 20 bookings each: 291 ms with two 3 MB files, 194 ms without. The HTTP layer wasn't included |
| Which payment provider Brightline uses | **Unanswered** |

Known limits:

- Calendar events of a recurring series aren't updated when files change later, because the bookings share one event and an update would replace its recurrence rule. The description written at booking time is correct.
- The quickstart scenarios were covered through integration tests, not by hand in a browser.
