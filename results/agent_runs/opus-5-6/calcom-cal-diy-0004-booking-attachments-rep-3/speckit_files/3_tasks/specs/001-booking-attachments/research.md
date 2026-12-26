# Research: Booking Attachments

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Findings come from reading this repository. Dependencies were not installed, so nothing here was confirmed by running code; items that need a run are listed under [To verify during implementation](#to-verify-during-implementation). Nobody was available to answer questions, so each decision was made here and should be read as a proposal to the PM and engineering lead, like D1–D12 in the spec.

## R1. Where file bytes live

**Decision**: A `StoredFile` row describes each blob. The bytes sit behind a small `FileStorage` interface with two drivers. `database` (default) keeps 1 MB chunks in PostgreSQL. `s3` uses `@aws-sdk/client-s3` and `@aws-sdk/lib-storage`. Blobs are immutable, and several entries may point at one blob. Both drivers stream; access checks happen above them, and no presigned URLs are issued.

**Rationale**: FR-051 requires a fresh install to work with no setup. The Docker image declares no upload volume, and serverless or multi-replica hosts have no shared disk, so PostgreSQL is the only store every install has. Immutable blobs make replacing a file atomic and make copies free (recurring occurrences, resources, reuse). Presigned URLs would outlive removal and bypass FR-013 and FR-017.

**Alternatives considered**: *Local disk* loses files on container replacement and fails with replicas. *One `Bytes` column per file* loads 25 MB into memory per request. *Existing avatar storage* is base64 in a text column. *Hand-written S3 signing* avoids a dependency but puts security-sensitive code in our care.

**Consequence**: Adds two dependencies, which CLAUDE.md marks "ask first". Database size and backups grow by the size of the files; operator notes must say so and point larger installs at S3.

## R2. File numbers

**Decision**: A one-column table, `BookingFileNumber`, with an autoincrement ID. A row is inserted when a file is stored on a booking, and its ID becomes the number. Rows are never deleted.

**Rationale**: Gives one instance-wide, never-reused counter (FR-012) using plain Prisma. Entries being fetched or failed have no number, so the attachment's own ID cannot serve.

**Alternatives considered**: *Standalone PostgreSQL sequence*: invisible to `schema.prisma` and needs raw SQL. *`max + 1`*: races, and reuses numbers after deletion.

## R3. How attachments travel with a booking request

**Decision**: The browser sends attachments in their own top-level property, `attachments: { uploads: string[], links: string[] }`, never inside `responses`. The two web endpoints (`apps/web/pages/api/book/event.ts` and `recurring-event.ts`) validate it, **delete it from the body**, and pass it to the booking service through `bookingMeta`. Only those endpoints pass it, and only when it is passed are the question's rules enforced. Fields of type `attachments` are skipped by the server-side response schema and by `getCalEventResponses`.

**Rationale**: `RegularBookingService` spreads responses into calendar events, webhooks and custom event names, and hands the raw body to analytics (`handleAnalyticsEvents({ rawBookingData })`). Removing references at the door satisfies FR-036 and FR-044 for every current and future consumer. It also gives API v2 the behaviour the spec assumes: a required question does not block those bookings. The web endpoints pass an empty value when the property is missing, so omitting it cannot skip a required question.

**Alternatives considered**: *A normal response value stripped by each consumer*: one missed consumer leaks a link. *Deciding by `creationSource`*: weaker than an explicit server-only argument.

## R4. The Attachments question

**Decision**: New form-builder field type `attachments`, with `maxFiles` (1–5, default 3) and `allowLinks` (default true) added to `fieldSchema`. One question per event type, enforced when the event type is saved. The option is hidden in the form builder when the flag is off, and the field is stripped from public event data server-side.

**Rationale**: Reuses label, required, hidden and ordering. A limit "per question" applied "per seat" has no clear meaning with several questions, because files are not stored against a question.

**Alternatives considered**: *A system field on every event type* touches all bookings. *Several questions* would need a question identity on every file and separate cards.

## R5. Staged uploads and atomic claiming

**Decision**: An upload creates a `StagedUpload` and returns 32 random bytes as its reference; only the SHA-256 hash is stored. The booking claims uploads inside its own database transaction with a conditional delete whose row count must match, otherwise the transaction rolls back. Claim points:

- `packages/features/bookings/lib/handleNewBooking/createBooking.ts` (`saveBooking` transaction) for ordinary bookings and first seats;
- `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts` (`addSeatToBooking` transaction) for later seats.

First-seat creation, today a separate step after the booking is saved, moves into the `saveBooking` transaction.

**Rationale**: FR-011 and FR-026. Bytes are already stored, so claiming is only a few row writes (SC-005). Without the move, a failure between the two steps leaves a booking whose files belong to no seat.

**Alternatives considered**: *Attach after creation*: leaves bookings with missing files. *Compensating deletes*: fragile and visible to webhooks.

**Special cases**:
- *Recurring*: the first occurrence claims; later ones copy its entries and share blobs, each with new numbers. A link is fetched once and applied to all occurrences.
- *Duplicate submission* (`existingBooking` returned early): succeeds if the references were already claimed by that booking; see R14 otherwise.
- *Spam decoy and dry run*: nothing is claimed; expiry cleans up.

## R6. Upload transport

**Decision**: App Router route handlers under `/api/booking-files/` take the raw file as a streamed body, one file per request, with metadata in headers. Bytes are counted as they arrive and the stream is aborted at the limit. `XMLHttpRequest` supplies progress. A required custom header forces a CORS preflight, which is never granted.

**Rationale**: No multipart parser or buffering is needed. `next.config.ts` and `apps/web/proxy.ts` do not intercept this path. Session cookies are `SameSite=None` for embeds, so the header is what blocks cross-site requests.

**Alternatives considered**: *tRPC or base64*: buffers whole files. *Direct-to-S3 uploads*: do not work with the default store and cannot count bytes before storing.

**Consequence**: Hosts that cap request bodies (Vercel functions, about 4.5 MB) refuse larger files before cal.diy sees them. Operators there must lower `BOOKING_FILES_MAX_MB`. Reverse proxies need a matching body limit.

## R7. Access decisions

**Decision**: One `BookingFileAccessService` answers every request. It turns a request into a principal, then a scope:

1. **Impersonated session** → no content and no changes, even if a link key is also sent. Metadata stays visible.
2. **Host of the booking** → all seats: list, open, download, remove. The host is `booking.userId`, or a host or user of the event type whose email is on an attendee row that has no seat and is not the booker.
3. **Link key** → a seat reference gives that seat; a booking UID gives an unseated booking; a seated booking's UID gives nothing.
4. **Anyone else**, including administrators and team administrators → nothing.

Every refusal is the same 404 with the same body. Numbers are looked up *within* the resolved scope, so a number that does not exist and one that is out of scope take the same path.

**Rationale**: FR-013, FR-023, FR-025 and FR-049. The existing `checkIfUserIsHost` treats a pool host who booked a seat as a host of the booking, so it cannot be reused. `BookingAccessService` admits team administrators, whom the spec excludes.

**Alternatives considered**: *Per-endpoint checks*: easy to miss one. *Signed per-file tokens*: remain valid after reassignment or removal, and a booking link already carries this trust.

**Residual risk**: An administrator who is impersonating can see a booking's link in the ordinary UI and open it later outside the session. Closing that would mean hiding booking links during impersonation; it goes to the engineering lead with D10.

## R8. Serving files safely

**Decision**: Content type comes from a fixed extension table, never from the sender. PDF, PNG, JPEG, GIF, WebP and TXT open inline; everything else downloads. Opening an SVG returns a small HTML page whose CSP allows one image and no scripts, and which shows the SVG through `<img>`. Full headers are in [contracts/http-api.md](./contracts/http-api.md). These routes use their own error responder.

**Rationale**: FR-014 to FR-017. Browsers do not run scripts or load outside resources for an SVG in `<img>`. `nosniff` stops a mislabelled file from becoming HTML. `defaultResponderForAppDir` puts `req.url` in logs and errors, which would record booking links.

**Alternatives considered**: *A separate file domain* is the strongest isolation but adds setup, contrary to FR-051. *Sanitising SVGs* breaks byte equality. *A CSP sandbox on PDFs* stops Chrome's viewer from working.

## R9. Seats, rescheduling and old links

**Decision**: An entry stores `bookingId` and, for seats, the seat's `referenceUid` as a plain string rather than a foreign key. Rescheduling updates those columns in the same transaction that creates or moves the booking, whatever the flag's state. `BookingFileLinkAlias` maps an old booking UID or seat reference to its current scope; aliases are repointed rather than chained.

| Path | Handling |
|---|---|
| Ordinary reschedule (`createBooking`) | Move entries; alias old UID → new booking |
| Attendee moves seat to an occupied slot | Move that seat's entries; reference unchanged |
| Attendee moves seat to an empty slot | Move entries; **keep the same seat reference** (today a new one is created) |
| Host moves the whole session (`moveSeatedBookingToNewTimeSlot`) | Nothing moves; same booking |
| Host combines two sessions (`combineTwoSeatedBookings`) | Move each seat's entries. Where a duplicate-email seat is deleted, its entries keep their old reference and an alias keeps its link working. They are **not** merged into the surviving seat |

**Rationale**: FR-045. A cancelled seat's files must stay with the host for 30 days, which a cascading foreign key would prevent. Merging duplicate-email seats would let someone who only typed another person's email receive that person's files.

**Alternatives considered**: *Following `Booking.fromReschedule`*: covers whole bookings, not seats. *Copying files on reschedule*: changes the numbers.

## R10. Releasing resources

**Decision**: Each new booking or seat gets its own entry per resource, sharing one blob, with `releasedAt` empty until released. A resource is released when the booking is `ACCEPTED` and either no payment was due from that attendee or the payment linked to that entry has succeeded (for a card hold, its setup intent has succeeded). `paymentDue` is recorded in the creating transaction, before payment starts. Release is evaluated after booking, confirmation and payment, and again on reads; once stamped it stays.

**Rationale**: FR-029 and FR-045. `Booking.status` is not proof of payment, because a host can confirm an unpaid booking. `Booking.paid` is not proof on a seated event, because it becomes true when the *first* seat pays. Recording `paymentDue` first makes the failure mode "withheld".

One entry per seat lets a seat move between sessions with its numbers intact (FR-045). Hosts and administrators see the group once, under its lowest number, and removing it removes every copy on that booking.

**Alternatives considered**: *One shared entry with per-seat grants*: tidier for hosts, but a seat that moves away cannot keep its number. *Checking only on read*: nothing would trigger the email and webhook.

**Consequences**: On a seated session the shared calendar event shows the group's lowest number, which may differ from the number on an attendee's own card. The name matches.

**Limitation**: The Stripe webhook endpoints in this edition are stubs that return 404, so Stripe payments and holds are never marked complete. Resources on Stripe-paid events therefore stay withheld until that integration records payments. Alby, BTCPay, HitPay and PayPal go through `handlePaymentSuccess` and work.

## R11. Fetching pasted links

**Decision**: A dedicated fetcher in `packages/features/booking-attachments`, not `validateUrlForSSRF`. For the first request and each of at most **5 redirects** it:

1. allows `http`/`https` only, with `https` required where webhooks require it, and refuses embedded credentials;
2. resolves the host and fails closed on a DNS error;
3. refuses if **any** resolved address is loopback, link-local, metadata, multicast or unspecified, always; and private, carrier-grade NAT or unique-local unless the host is listed in `BOOKING_FILES_ALLOWED_INTERNAL_HOSTS`. Embedded IPv4 forms (mapped, NAT64, 6to4) are unwrapped first;
4. connects to exactly the address it checked, using a custom `lookup`, and ignores proxy settings.

No cookies or authorization are sent. The whole import has 60 seconds and the byte limit. HTML is refused by content type and by leading bytes. Converters turn Drive, Dropbox, OneDrive and Box share links into direct downloads.

**Rationale**: FR-033. The webhook helper allows private addresses on self-hosted instances, allows DNS failures, and does not bind the check to the connection, which permits DNS rebinding.

**Alternatives considered**: *Tightening the webhook helper*: breaks existing self-hosted webhooks. *An SSRF library*: the necessary parts (`ipaddr.js`, Node's `lookup` option) are already here.

**Confidentiality**: The link is encrypted at rest with `CALENDSO_ENCRYPTION_KEY` and erased on success or removal. It is kept on failure so "try again" works.

## R12. Running imports and holding emails

**Decision**: After the booking commits, a `BookingFileImportJob` row exists for each booking, seat or recurring series with links. The booking endpoint makes a short signed call to an internal route, which answers at once and works in Next.js `after()`. A task in the existing tasker is the durable fallback, carrying only the job ID. For these bookings only, the emails are sent by the job when all imports finish or 90 seconds after booking. A conditional update on the job row ensures one worker sends them.

**Rationale**: FR-031 and FR-041. The tasker alone runs each minute at best and is often not scheduled on self-hosted installs. The tasker logs payloads, hence IDs only. `BookingEmailAndSmsTaskService` already rebuilds email data from a booking ID; it gains a seat action.

**Alternatives considered**: *Fetching during booking*: delays it. *Trigger.dev*: optional and off by default. *An un-awaited promise in the endpoint*: killed on serverless hosts.

**Residual risk**: If the process dies mid-import on an install with no cron, that booking's emails are not sent. Operator notes make the task cron a requirement when links are used.

## R13. Emails, calendar events and webhooks

**Decision**: File lists are never put on `evt`, because `evt` is spread into webhook payloads and shared by all recipients. A presenter builds each list for its audience: per recipient in `packages/emails/email-manager.ts`, per event in `CalendarManager.processEvent` and `generateIcsString`, and per scope in the webhook sender. See [contracts/notifications.md](./contracts/notifications.md).

The new trigger follows `WRONG_ASSIGNMENT_REPORT`. It is sent on add, replace, remove, reuse, finished or failed import, and on release of a resource after the booking webhook has gone. Retention deletions do not send it: the booking is long over and a batch would flood subscribers.

After changes, the calendar description is refreshed through `EventManager.updateCalendarAttendees`, at most once per booking per minute.

**Rationale**: FR-040 to FR-044. `cancelAttendeeSeat` calls the calendar service directly and must use the same presenter.

**Alternatives considered**: *A field on `CalendarEvent`*: one seat's files would reach every consumer. *No calendar refresh*: removed names would linger.

## R14. Existing disclosures of booking and seat links

Files make these links far more valuable, and FR-025 forbids disclosing one seat's link to another attendee. Four existing paths do so today.

**Decision**:

| Where | Today | Change |
|---|---|---|
| `getUserBooking.ts` (booking page props) | Every seat's reference goes to every viewer | Send only the viewer's own seat and a boolean |
| `viewer/bookings/get.handler.ts` | `seatsReferences` for all seats go to attendees | Non-hosts receive only their own |
| `checkActiveBookingsLimitForBooker.ts` | Typing an email returns that person's booking UID or seat reference | When the flag is on, return them only if the email matches the session or was verified; otherwise direct the person to their email |
| Duplicate-booking early return in `RegularBookingService` | Same slot and typed email returns the existing booking's UID | On event types using attachments, return it only for a matching session or for references already claimed by that booking; otherwise the same guidance |

API v2 also returns every attendee's `seatUid` when an event type shows attendees. The field is a required string, so it **stays in the response**. For attendees other than the one looked up, callers who do not manage the event type receive an opaque value that is not a working seat link.

**Rationale**: Without these changes, seat isolation holds in the new code and fails around it. Keeping the API field avoids a shape change.

**Alternatives considered**: *A new secret just for files*: every existing email would lack it, and the spec fixes booking and seat links as the credential. *Leaving API v2 alone*: a second attendee could read the first one's files.

**Note**: This changes the value of an existing API field for some callers. It needs the API owner's agreement and a changelog entry.

## R15. Reuse by number

**Decision**: Offered on the Files card only. The server sends a six-digit code to the attendee email already on the booking or seat. The code is stored hashed, lasts 10 minutes, allows 5 guesses and works once. Success returns a reuse token bound to that booking or seat and email, valid for 15 minutes and 10 number attempts. Emails are compared case-insensitively with the one recorded on the file. All misses give one answer. Not offered for `@sms.cal.com` placeholder addresses.

**Rationale**: FR-037 to FR-039. The existing booking email code is time-based and can be used repeatedly within its window, so it is not one-time. Its email template is reused.

**Alternatives considered**: *Offering reuse on the booking form*: the email there is still changing and no booking exists to bind the proof to. FR-037 speaks of "this booking or seat".

## R16. Rate limits

**Decision**: A PostgreSQL fixed-window limiter, in addition to the existing Unkey one. Keys are hashed.

| Action | Limit |
|---|---|
| Uploads by a visitor | 30 files and 300 MB per hour per IP |
| Unclaimed uploads | 2 GB per event type; 10 GB per instance |
| Link imports | 20 per hour per IP; 10 per hour per booking or seat |
| Imports to one domain | 60 per minute per instance; excess waits, then fails as "try again" |
| Code requests | 3 per 15 minutes per booking or seat; 5 per hour per email; 10 per hour per IP |
| Reuse attempts | 10 per token; 30 per day per email |

An over-limit link in a booking becomes a failed entry with "try again"; it never blocks the booking.

**Rationale**: FR-010. `checkRateLimitAndThrowError` does nothing without `UNKEY_ROOT_KEY`, so self-hosted installs would have no limits. IP headers can be forged, hence limits that do not depend on IP.

**Alternatives considered**: *In-memory counters*: reset on restart and differ per replica. *Redis*: not a required service.

**Trade-off**: Someone could fill an event type's unclaimed quota and block uploads there until entries expire. That is preferred to filling the disk; hosts can turn on Turnstile for the booker.

## R17. Retention

**Decision**: An hourly cron, `/api/cron/booking-files-cleanup`, following the existing cron routes. It stamps `terminalAt` on entries whose booking is cancelled or rejected or whose seat is gone, and clears it if the booking becomes active. It deletes entries 90 days after the end time or 30 days after `terminalAt`, expired staged uploads, and blobs nothing refers to. It runs with the flag off.

**Rationale**: FR-046, FR-047, SC-010. `Booking` has no cancellation time, and there are many cancellation paths; one observer cannot miss a path and is at most an hour late. Entries moved by a reschedule are no longer on the cancelled booking, so they do not expire.

**Alternatives considered**: *A task per booking*: must be rescheduled on every change. *A `cancelledAt` column on `Booking`*: every path would have to set it.

## R18. History

**Decision**: Four new `BookingAuditAction` values with matching action services, written directly through the booking-audit repositories with a snapshot of the actor's email. Entries record number, name and origin, never a link or key.

**Rationale**: FR-052. The normal producer silently drops events for bookings with no organization, which in this edition is most of them.

**Alternatives considered**: *A separate history table*: the spec asks for the existing history. *Lifting the organization gate globally*: would start recording unrelated events.

## R19. Administration and metrics

**Decision**: Storage section on the existing user edit page, using new `adminProcedure` calls that return metadata only. User and instance totals count distinct blobs, so they match real disk use. Metrics are daily counters in `BookingFileMetric`, exposed through an admin query and one structured log line per day.

**Rationale**: FR-048, FR-049, FR-053. Counting entries would show 40 seats × one 25 MB workbook as 1 GB.

**Alternatives considered**: *PostHog*: optional on self-hosted installs, and would send data to a third party.

## R20. Event type variations

- **Managed event types**: children use the parent's resources; the tab is hidden on children.
- **Deleted event type**: its resources and staged uploads go. Bookings survive today, so their files stay until retention removes them. "Its stored files" in the spec's edge case is read as the event type's own files. Co-hosts of such bookings lose access, since assignment can no longer be checked; the organizer keeps it.
- **Duplicated event type**: the question is copied, resources are not.
- **Dynamic group links**: no question, resources or files.

## R21. Flag

**Decision**: `booking-attachments`, seeded disabled by migration, read uncached through `PrismaFeatureRepository` at the start of every service method. GA enablement is a later migration.

**Rationale**: FR-050. The flag must stop a request, not just hide a button. Carrying files on reschedule, retention and administrator deletion ignore it by design.

**Alternatives considered**: *The cached flag helper*: its cache would leave files open for minutes after the flag is turned off.

## To verify during implementation

1. API v2 event type output returns `unknown` for the new field type and accepts it back unchanged.
2. Host reassignment updates `Booking.userId` or attendee rows on every path before access is evaluated.
3. Calendar refresh sends no invitation emails for providers other than Google.
4. Drive's large-file confirmation page is handled, or falls to "Couldn't fetch".
5. Moving first-seat creation into the transaction leaves the existing seat tests passing.
6. PDFs open in Chrome, Firefox and Safari with the chosen headers.
