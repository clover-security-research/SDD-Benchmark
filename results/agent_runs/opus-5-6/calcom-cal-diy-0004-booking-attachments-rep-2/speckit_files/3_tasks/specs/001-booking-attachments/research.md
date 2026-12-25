# Phase 0 Research: Booking Attachments

**Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Findings come from reading this checkout. Dependencies are not installed here, so nothing was executed. Items marked **verify** must be proven during implementation.

## Findings that constrain the design

| # | Finding | Where | Consequence |
|---|---|---|---|
| F1 | Seat reference UIDs are disclosed to people who do not hold that seat | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx`, `packages/features/bookings/lib/getUserBooking.ts`, `packages/trpc/server/routers/viewer/bookings/get.handler.ts`, `apps/api/v2/src/platform/bookings/2024-08-13/services/output.service.ts` | A seat UID is not proof of a seat until these are closed (R4) |
| F2 | Both Stripe webhook routes return 404 ("not available in community edition"). Only PayPal, Alby, HitPay and BTCPay call `handlePaymentSuccess` | `apps/web/pages/api/stripe/webhook.ts`, `apps/web/pages/api/integrations/stripepayment/webhook.ts` | Stripe payments and card holds never complete here, so resources for them would never unlock (R8) |
| F3 | The shared permission check always returns true | `BookingAccessService.ts`, `eventTypes/util.ts` | Files need their own host policy (R3) |
| F4 | `packages/lib/rateLimit.ts` does nothing without `UNKEY_ROOT_KEY` | same | Required limits need a database limiter (R13) |
| F5 | The booking audit skips bookings with no organization, or with the audit flag off; no caller of its producer was found | `packages/features/booking-audit/` | FR-044 needs a path that always records (R15) |
| F6 | `task-processor.ts` prints whole task payloads | `packages/features/tasker/task-processor.ts` | Scheduled webhook payloads would log booking links; log ids and types only (R15) |
| F7 | `validateUrlForSSRF` resolves DNS separately from the request, fails open on DNS errors, and allows loopback when self-hosted | `packages/lib/ssrfProtection.ts` | Not sufficient for imports (R10) |
| F8 | Paid bookings are created before payment. Later paid seats join a booking that is already accepted | `RegularBookingService.ts`, `createNewSeat.ts` | Entitlement is tracked per seat on seated events (R8) |

## R1. Where the code lives

- **Decision**: One vertical slice, `packages/features/booking-attachments/`, holding repositories, services, storage, link import, jobs and DI. HTTP routes go in `apps/web/app/api/booking-files/`, web UI in `apps/web/modules/booking-attachments/`, and tRPC procedures in existing routers.
- **Rationale**: Matches `agents/rules/architecture-vertical-slices.md` and `architecture-features-modules.md`. Booking code calls a small set of services.
- **Alternatives considered**: Extending `packages/features/bookings` (already very large); a new workspace package (more build wiring, no benefit).

## R2. Storing contents

- **Decision**: A `BookingFileBlob` row per stored object. The `db` backend keeps bytes in `BookingFileChunk` rows of up to 1 MiB; the `s3` backend keeps one private object. Both implement one streaming `BlobStore` interface, and the application always proxies reads.
  - Blobs are immutable. Copies (recurring occurrences, resources, reuse) share a blob; replacing a file creates a new one.
  - Writing: create the row as incomplete, stream while counting bytes, then mark it complete. A byte count that differs from `Content-Length` is a failure, never a truncated file.
  - Deleting: lock the row, confirm nothing refers to it, set `purgingAt`, delete the stored bytes, then delete the row. New references to a purging blob are refused. The sweep retries unfinished purges.
- **Rationale**: Chunks avoid holding 25 MB per request in memory. Sharing keeps a 52-occurrence series from storing 52 copies. Proxying gives immediate revocation (FR-013) and identical behaviour across backends (FR-048).
- **Alternatives considered**: One `Bytes` column (whole file in memory); PostgreSQL large objects (separate lifecycle, poor Prisma support); presigned S3 links (outlive revocation, bypass safe headers); a physical copy per booking (simple, but multiplies storage).
- **Accounting**: Per-user totals count each booking's file at full size. The instance total shows both that sum and the bytes actually stored, because shared blobs make them differ.
- **S3 client**: `@aws-sdk/client-s3`, imported only when S3 is selected. It is **not** in `yarn.lock`, so it is a new dependency needing maintainer approval. Hand-written request signing was rejected as security-sensitive code with no advantage. The built-in backend does not depend on it.

## R3. Host access

- **Decision**: A dedicated `BookingFileAccessService`. A user is a host if they are `booking.userId`, or are listed in the event type's `hosts` or `users`. If the event type was deleted, only the organizer qualifies. Team role, organization role and administrator role are not consulted.
- **Rationale**: Implements FR-010 directly. Existing checks either always pass (F3) or also require the host's email among the attendees, which would wrongly exclude round-robin hosts.
- **Alternatives considered**: `doesUserIdHaveAccessToBooking` (unsafe); fixing the shared stub (changes behaviour well beyond this feature).

## R4. Seat access

- **Decision**: Seat links are `?booking=<booking uid>&seat=<seat reference uid>`. The seat must exist now, and the file must belong to it or be an unlocked resource on its booking. A booking is treated as seated if it has seats, its event type has seats, **or** the file is marked seated; the shared uid then grants nothing.
- **Prerequisite**: Close F1 first. Non-hosts receive only their own seat's reference. API v2 omits the already optional `seatUid` values the caller is not entitled to, and the change is documented. Also remove `attendeeSeatId` from the event used for shared calendar entries, because platform manage links would otherwise include it.
- **Seat identity on reschedule**: When rescheduling a seat creates a new booking, the new seat keeps the old `referenceUid`, so earlier links still work.
- **Rationale**: The seat UID already authorises cancelling and rescheduling, so it is the natural proof once it is private. Storing the seated state on the file keeps it private even if seats are later turned off.
- **Alternatives considered**: A second secret per seat (every email and page would need both, while the leaked UID would still allow cancelling); signed attendee links (would not work from the booking page).

## R5. Refusals, sessions and forged requests

- **Decision**:
  - All refusals and missing files return the same 404 body and headers.
  - A browser navigation with no link parameters and no session is redirected to login for **every** number, so host email links work without revealing which exist.
  - Contents are refused in any impersonated session, even when a valid booking link is supplied.
  - Changes authorised by a session use tRPC, or methods and content types that force a CORS preflight. No CORS headers are sent. Link-authorised changes always need the link parameters.
- **Rationale**: FR-011, FR-012. Session cookies can be sent cross-site to support embeds, so cookies alone must not authorise a change.
- **Alternatives considered**: 403 for known files (reveals existence); a CSRF token (the preflight covers it).
- **Known limit**: Non-seated booking links are shareable keys (FR-009). An administrator who impersonates a host can read a booking's uid on screen and open the link in another browser. The plan blocks the impersonated session but cannot close this without changing how booking links work. See [plan.md](./plan.md#open-items-for-maintainers).

## R6. Serving contents safely

- **Decision**: Display inline only when extension and declared type map to the same viewable kind (PDF, TXT, PNG, JPEG, GIF, WebP, SVG), and send that kind's canonical type. Otherwise send `application/octet-stream` as a download. Exact headers are in [contracts/http-booking-files.md](./contracts/http-booking-files.md#response-headers).
- **Rationale**: `nosniff` with an agreed canonical type stops a web page disguised as an image or PDF from being treated as HTML. `CSP: sandbox` disables scripts in SVGs. PDFs are served without `sandbox` because it prevents Chrome's viewer from loading ([Chromium report](https://groups.google.com/a/chromium.org/g/chromium-bugs/c/z5hA0H6LFws), [Atlassian's exclusion](https://support.atlassian.com/jira/kb/pdf-attachments-fail-to-load-in-chrome-on-jira-data-center/)).
- **Verify**: PDFs open and script-bearing files stay inert in Chrome, Firefox and Safari.
- **Alternatives considered**: A separate file domain (strongest isolation, but adds setup for self-hosters); rewriting SVGs (breaks FR-003); detecting types from contents (not required, and still untrusted).

## R7. Claiming uploads atomically

- **Decision**: Claims run inside the transactions that already create bookings (`createBooking.ts`) and seats (`addSeatToBooking` in `createNewSeat.ts`). First-seat creation moves into the booking transaction. Any failed claim rolls back the whole booking.
  - The staged identifier is 32 random bytes; only its hash is stored.
  - A single booking consumes the staged row. A recurring series uses a claim key generated **on the server**, letting each occurrence copy the file; the staged rows are deleted when the series completes.
  - Limits are checked while holding a row lock on the booking.
  - Dry runs and the spam-decoy path never claim files.
- **Rationale**: FR-006 and FR-007. A client-supplied series id could be used to claim one upload for unrelated bookings.
- **Existing behaviour kept**: Occurrences are created one at a time, so a later failure leaves earlier ones booked, each with its files.
- **Alternatives considered**: Claiming after creation with compensation (leaves bookings missing required files).

## R8. When resources unlock

- **Decision**: One idempotent `deliverResources` call, made after a booking is confirmed and any payment or card hold has succeeded, and before that step's emails and webhooks are built.
  - `BookingResourceDelivery` records that a booking received its resources, so a retry or later seat never adds duplicates or restores a resource the host removed.
  - Non-seated bookings unlock on that record. Seated bookings unlock per seat, using the seat's own payment.
  - Hooks: automatic confirmation in `RegularBookingService`, `createNewSeat`, `handleConfirmation`, `confirm.handler.ts` and `handlePaymentSuccess`. If payment and confirmation are both needed, whichever comes second unlocks.
  - On reschedule the delivered set moves and is not refreshed. It is locked again if the new booking is unconfirmed or unpaid.
  - Managed child event types use the parent's resources, shown read-only.
- **Stripe (F2)**: Delivery hooks into the shared payment-success function, so it works for the providers that call it and will work for Stripe if its webhook is restored. Until then Stripe-paid bookings stay locked. Restoring it is a separate payment change and a **release dependency** for paid events that use Stripe.
- **Alternatives considered**: Evaluating the event type's resources on each view (host edits would change existing bookings); unlocking on booking status alone (a paid seat joins an accepted booking).

## R9. Reschedule, merge and cancel

- **Decision**:

| Case | Attendee files | Resources |
|---|---|---|
| Non-seated reschedule | Rows move, same numbers. Old uid added to `formerAccessUids` for reading only | Rows and delivery record move |
| Host moves a seated session to a new time | Unchanged, same booking | Unchanged |
| Seat moves to another session | That seat's rows move | Target keeps its set. If it has none, copy the old session's; if the old session empties, move them |
| Two sessions merge | Rows move; a dropped duplicate seat's files go to the surviving seat | Kept once |
| Seat cancelled | Kept for hosts, 30-day clock starts, the seat link stops working | Unchanged for others |
| Reschedule requested, not yet rebooked | Stay on the cancelled booking and move when rebooked | Same |

  - An old link to a resource left on another session resolves to the matching resource on the seat's current booking.
  - Shared seated booking uids are never added to `formerAccessUids`.
  - Merged seats may exceed the limit; existing files stay and no more can be added.
- **Rationale**: FR-033, FR-035 and the reschedule edge cases.
- **Alternatives considered**: Copying on reschedule (changes numbers); redirecting through booking chains on every read (slow, fragile).

## R10. Fetching links

- **Decision**: A dedicated `SafeLinkFetcher` built on Node's `http`/`https` with a custom `lookup`.
  - For each hop: parse, apply the instance's webhook URL rules, resolve, check every address, connect only to a checked address. TLS still verifies the host name.
  - Always refuse loopback, unspecified, link-local, metadata and the IPv4-mapped forms of these. Private ranges are allowed only when self-hosted. Hosted instances require HTTPS. DNS errors refuse.
  - No cookies, credentials, referrer or proxy settings. URLs with embedded credentials are refused.
  - At most 5 redirects, 60 seconds in total, and the size limit counted on decoded bytes as they stream. Request `identity` encoding.
  - HTML content, or a missing or unaccepted extension, is a failure.
- **Provider links**: Google Drive files use the direct download host; native Google documents have no stored file and are reported as unsupported. Dropbox uses `dl=1`, Box its shared static download and OneDrive its share-content address. Rewritten links pass through the same checks.
- **Verify**: These provider formats are not stable public contracts. Large Drive files can show a virus-scan page, which counts as a failure. Keep the rules as small tested functions and run a scheduled check against real public links (SC-009).
- **Alternatives considered**: Extending `validateUrlForSSRF` (would change webhooks); `undici` with a custom dispatcher (not in the lockfile); provider APIs (need credentials).

## R11. Running background work

- **Decision**: Record work durably first, then start it.
  - `ENABLE_ASYNC_TASKER=true`: trigger.dev tasks `booking-attachments.import-link` and `booking-attachments.retention`.
  - Otherwise: a row in the internal `Task` table, plus an immediate unawaited run in the server process, with the once-a-minute cron as recovery.
  - Payloads contain ids only. A lease on the attachment prevents double processing. Finishing updates the row only if it still exists and still holds the lease, so a removed file never returns.
- **Rationale**: The existing synchronous fallback would hold the booking response for up to 60 seconds, breaking SC-008. The booking endpoints are Pages Router routes, so the plan does not rely on Next.js `after()`.
- **Limit**: On serverless hosting without trigger.dev, work may wait for the next cron run, which can exceed 90 seconds. Operators there should enable trigger.dev.
- **Alternatives considered**: Inline fetching; a separate queue service.

## R12. Holding emails for links

- **Decision**: When a booking includes links, record a `BookingFileEmailHold` in the same transaction and skip immediate sending. It is released once, by a conditional update, when all imports finish or at 90 seconds. Any confirmation, request or reschedule email becoming due during the hold joins it. Emails are rebuilt from the database through `BookingEmailAndSmsTaskService`.
- **Required fixes**: That service does not support seats, and its reschedule path looks up the original booking with the new booking's uid; it needs `fromReschedule`. Compare rebuilt and direct emails in tests.
- **Rationale**: FR-038. Bookings without links keep today's path.
- **Alternatives considered**: Storing the rendered event (keeps personal data in another place and goes stale); sending twice.

## R13. Limits and one-time codes

- **Decision**: A PostgreSQL limiter that stores recent hit times per hashed key under a row lock, giving exact rolling windows. A new verification record bound to booking, seat and email: six random digits stored as a keyed hash, 10-minute expiry, 5 attempts, single use. Success sets an `HttpOnly`, `SameSite=Lax` cookie containing a random token whose hash is stored, valid for 30 minutes.
- **Rationale**: F4. Existing email codes are time-based per address, reusable and not tied to a booking. The largest window holds 60 entries, so an exact log is cheap.
- **Client identity**: Uses `getIP`, which trusts forwarded headers, so operators must run behind a proxy that sets them. People sharing one office address share the allowance.
- **Alternatives considered**: Requiring Unkey or Redis (extra setup); fixed windows (allow almost twice the limit at the boundary).

## R14. Emails, calendars and webhooks

- **Decision**: One `BookingFilePresenter` returns the files for a named audience: host, attendee, seat, shared calendar or webhook. `CalendarEvent.files` is optional and is set on a **clone per recipient**; if absent, nothing is listed.
  - Attendee emails for seats link to the seat's own booking page.
  - Calendars list numbers and names only. Shared seated entries list resources only. Calendars refresh, best effort, after later changes.
  - Seated webhook links carry an HMAC over the file number, using a key derived from `NEXTAUTH_SECRET` for this purpose only. They allow reading that file only.
- **Rationale**: Today one event object is shared by all recipients, so adding files to it directly would expose them between seats.
- **Alternatives considered**: Filtering inside each template (easy to miss one); sending the seat UID in webhooks (would allow cancelling the seat).

## R15. Audit, logs and measurement

- **Decision**: Add audit actions for file added, replaced, removed and reused. Write them through the existing consumer service, bypassing the organization and flag conditions **for these actions only**. Actors use existing audit actors; administrator and retention deletions carry an explicit reason. Audit data holds file number, origin and reason, not file names, links or emails.
- **Logging**: Structured logs use ids, host domain, status and duration. Task processing logs only task id and type (F6).
- **Measurement**: An append-only `BookingFileMetric` table without personal data, because retention deletes the source rows. An administrator report combines it with current event type settings. The dates and ratios of SC-002 and SC-003 come from Fernwood and support tooling, not this feature.
- **Alternatives considered**: Turning the whole audit on for every booking (much wider effect); a third-party analytics service (private data leaves the instance).

## R16. Retention

- **Decision**: Cancelling or rejecting stamps `cancelledAt` on the files. The daily job deletes files whose booking ended 90 days ago or whose stamp is 30 days old. It also stamps any missed cancellations using `Booking.updatedAt`, removes expired staged uploads and codes, and purges unreferenced blobs, including those left by cascaded deletes. It runs whatever the feature flag says, in batches, and resumes after failure.
- **Rationale**: FR-041, FR-042 and SC-010. Files moved by a reschedule are no longer on the cancelled booking, so they are unaffected.
- **Immediate deletion**: Known booking, event type and user deletion paths collect the blobs first and purge them after commit. The daily sweep covers the rest.
- **Operator need**: The daily cron must be scheduled on self-hosted instances. Staged uploads can last up to 24 hours beyond expiry in storage, though they stop being usable on time. To meet FR-004 more closely, the minute cron also removes a small batch of expired uploads.
- **Alternatives considered**: One delayed task per file (thousands of long-lived tasks that must be moved on reschedule).

## R17. Upload transport and hosting limits

- **Decision**: One file per request, as a raw `application/octet-stream` body, with name, size and declared type in the query or headers. The client uploads up to three at a time with progress and cancel.
- **Rationale**: Streams without a multipart parser. `apps/web/proxy.ts` does not match these routes; keep it that way, because Next.js otherwise [buffers and silently truncates bodies over 10 MB](https://nextjs.org/docs/app/api-reference/config/next-config-js/proxyClientMaxBodySize). The byte-count check in R2 catches any truncation.
- **Hosting limit**: Vercel limits function request bodies to [4.5 MB by default](https://vercel.com/docs/errors/FUNCTION_PAYLOAD_TOO_LARGE), with a [20 MiB beta](https://vercel.com/changelog/vercel-functions-now-support-request-bodies-up-to-20mib). Both are below the 25 MB default. Vercel operators must lower `BOOKING_FILES_MAX_MB`; the interface turns a platform 413 into the normal "too large" message.
- **Alternatives considered**: Resumable or chunked upload (not required; can be added behind the same staged identifier); direct-to-S3 upload (not available with built-in storage).

## R18. Form question and saved answers

- **Decision**: Add field type `attachments` to the shared form schema and builder, only for event type booking forms. Its answer is `{ files: string[], links: string[] }`. The server takes it out of the responses before anything is saved or sent.
- **Rationale**: Saved answers reach bookings, seats, emails, webhooks and calendars, which would expose upload identifiers and pasted links.
- **Reschedule**: Carried-over files count toward "required" and the maximum. Hosts rescheduling are not asked to attach files.
- **API v2**: Out of scope. A booking made there for an event type with a **required** Attachments question is refused with a clear field error. Document this for integrators.
- **Alternatives considered**: Storing the answer and redacting on output (too many outputs).

## R19. Rollout

- **Decision**: A migration seeds `booking-attachments` as disabled; design partners are enabled through team or user feature settings. A second migration enables it globally at GA. The flag is checked for the event type's owner or team on the server at every entry point, and for resources, questions, files and links. Retention and administrator deletion ignore it.
- **Rationale**: FR-047 and the "Feature turned off" edge case, including ignoring required questions.
- **Alternatives considered**: An environment variable (cannot target design partners).

## Resolved clarifications

No `NEEDS CLARIFICATION` items remain. Decisions made without a maintainer are listed in [plan.md](./plan.md#open-items-for-maintainers).
