# Booking attachments research

### Booking fields and public form

**Decision.** Extend the discriminated field definitions and widgets under `packages/features/form-builder/`, the advanced event-type FormBuilder and `apps/web/modules/bookings/components/BookEventForm/BookingFields.tsx`. Keep a stable question identifier, label, required, maximum (1–5, default 3), and allowLinks (default true) in EventType.bookingFields. Snapshot question settings at booking creation so the booked allowance and post-booking controls survive edits. Show the shared-seat audience before selection. Render Resources separately from public booking fields.

**Rationale.** Existing field editing, serialization and validation already serve personal and team bookers. Public booking responses can feed integrations; place staged handles and private import URLs in dedicated validated submission input and redact them from responses, event descriptions and logs.

**Alternatives considered.** Free-text links lose type and allowance enforcement. Storing bytes or bearer URLs in responses would expose intake through unrelated consumers.

### Creation, seats and reschedules

**Decision.** At actual persistence points in `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and `handleSeats/create/createNewSeat.ts`, bind each submission to its booking and attendee/seat in the same transaction. Publish delivery work after commit. Give a recurring submission one claim with independently numbered copies per successful occurrence. Snapshot resources once per new booking, including pending approvals and payments. Dry runs never claim files. On reschedule, transfer the existing file rows and allowances before old booking/seat deletion. For a split seat move only its contributed rows, retain the source folder for remaining seats, and snapshot destination resources only if creating a new folder. A whole-booking move preserves the numbered resource copies too. Verify actual instant persistence before wiring the finalizer; this checkout retains instant-related Prisma fields and token records but no dedicated instant creator in the web booking services.

**Rationale.** RegularBookingService returns early for an existing seated booking, and RecurringBookingService calls the regular creator per occurrence. A single hook at the end of the regular handler misses late seats and can run after notifications. A scope key per submission, seat and question prevents double claims under retries and concurrent limit checks.

**Alternatives considered.** Copying by attendee email merges independent seats. Rekeying everything on reschedule invalidates file references.

### Access and presentation

**Decision.** Resolve Booking.uid or BookingSeat.referenceUid to the current shared folder. Use the seat reference or bound submission attendee for writes, and take attribution from persisted records. Authorize host operations with a narrow query for Booking.userId or membership in the event type's assigned hosts (including legacy assigned users). Resource management requires the owner identity. If an event has no individually recorded owner, leave resource management unavailable until an owner is established. Team administration alone does not establish ownership. Use the public booking page, BookingDetailsSheet and BookingListItem for the Files card and aggregate count. Use English i18n keys. Reuse the booking email-verification delivery pattern with a purpose-bound, single-use challenge explicitly scoped to source number, destination booking/seat/question and email.

**Rationale.** BookingDetailsService delegates to BookingAccessService, which also grants team and organization administrators booking access. Its result cannot authorize attachment content. BookingSeat.referenceUid scopes seat writes while both seat holders can list the same folder. Existing unrelated booking/email verification proves a different operation.

**Alternatives considered.** A global lookup by number, inferred host privileges from a team role, or treating a typed email as identity violates booking scope and contributor confidentiality.

### Storage and cleanup (FR-002–004, FR-015–017)

**Decision.** Persist immutable original bytes behind a server-only storage interface. Default to PostgreSQL binary storage with bounded chunks and support a private S3-compatible bucket through a maintained client. Persist the backend and opaque object key with each stored object so readers can resolve existing data after a configuration change. Stage before publication, atomically switch the file's reference on replacement, and reclaim an object only once its last reference is gone. Use a durable deletion record to retry interrupted external deletes. Limit every stream as it is read, accepting exactly the configured limit and rejecting the next byte. Count organizer usage as live booking-copy bytes and label physical instance storage separately, including staging and originals.

**Rationale.** PostgreSQL is already required. Separating metadata from bytes keeps booking queries and admin cleanup metadata-only. Immutable storage allows resource snapshots and reused files to survive independent edits or expiry. The repository has no declared S3 client. Plan a scoped SDK dependency review with the adapter change. Follow the authenticated route pattern in `apps/web/app/api/cron/calendar-subscriptions-cleanup/route.ts` and register daily cleanup in `apps/web/vercel.json`, with the same endpoint available to self-hosted schedulers. Use indexed due dates, bounded batches, and compare current version/due time in the delete transaction. Reject expired claims synchronously even between sweeps.

**Alternatives considered.** A public bucket URL would bypass booking authorization after removal. Local disk would tie files to a particular web process. Encoding uploads in booking response JSON would inflate every ordinary booking read.

### Durable share imports (FR-005–006, FR-013, FR-019)

**Decision.** Commit a pending import and job intent with booking creation, immediately dispatch after commit and recover abandoned jobs from the database. The task carries a record ID. Permit only absolute HTTP(S), normalize known provider share links, then apply the instance webhook destination checks to the original URL, rewritten URL and each manually followed redirect. Enforce destination policy on the actual connection including DNS resolution. Bound redirect count, response bytes and total elapsed time across the entire chain. Use response Content-Disposition filename or the final path segment, validate the extension, and retain the supplied content type. Guard result publication by import attempt/version. Return a bounded, escaped, redacted status/diagnostic and clear secret source URLs after terminal processing. Log domain, outcome and elapsed time only.

**Rationale.** `packages/lib/ssrfProtection.ts` exposes the asynchronous destination check, including a self-hosted policy for internal hosts and separate cloud metadata protections. Its general-purpose validator also accepts certain non-network inputs, so imports need their own network URL boundary. Share secrets can occur in the path as well as the query. `packages/features/tasker/tasks/` and `apps/web/app/api/tasks/cron/route.ts` provide task recovery integration points. Schedule the first notices against a persisted 90-second deadline and wake on terminal transitions. Configuration, queue delays, and worker restarts must preserve the remaining delivery budget.

**Alternatives considered.** Automatic redirects skip per-hop checks. A live link cannot outlast its source. Passing the URL to generic task logs risks disclosing a share credential. Waiting for periodic polling alone could consume the entire email budget.

### First email and provider descriptions

**Decision.** Attach a ready-file projection to the existing booking message pipeline. After commit, enqueue an idempotent first-email dispatch keyed by booking, seat/recipient and message kind. Capture the creation deadline. Wake it on the last import settling or at creation + 90 seconds, whichever occurs first. Read ready rows at dispatch. With no imports, dispatch immediately. Cover scheduled, request/approval and awaiting-payment templates as well as both reschedule templates in `packages/emails/templates/`. Handle inline and Tasker paths through the same dispatch boundary (`packages/features/bookings/lib/BookingEmailSmsHandler.ts` and `tasker/BookingEmailAndSmsTaskService.ts` in the same directory). Keep booking creation and its DB transaction independent of remote fetch/email latency.

**Rationale.** The async task rebuilds the calendar event from the persisted booking through `packages/features/CalendarEventBuilder.ts`. Use separate projections for recipient-specific Open links in mail and number/name pairs in calendar and conferencing descriptions. Refresh provider descriptions when late imports become ready, preserving existing text and avoiding repeat invitation emails.

**Alternatives considered.** A single shared HTML attachment block would expose booking capabilities in provider descriptions. Waiting in the booking request would couple confirmation latency to remote imports.

### Integration and audit delivery

**Decision.** Extend both the booking webhook producer/payload factory under `packages/features/webhooks/lib/` and the existing direct booking webhook path in `packages/features/bookings/lib/service/RegularBookingService.ts`. Register BOOKING_ATTACHMENTS_CHANGED in the Prisma trigger enum, subscription UI and task schemas. Deliver the current ready collection for the booking, including an empty array on last removal. Reuse existing signing and retry handling. Require a configured signing secret for attachment-bearing delivery because `sendPayload.ts` otherwise emits a no-secret marker. Preserve legacy unsigned booking-event delivery without file capabilities. Commit file mutation and a uniquely keyed delivery intent together, then publish after commit. A retried mutation produces one logical change.

**Rationale.** Queue and direct delivery coexist. The booking audit already supports guest, attendee and user actor resolution in `packages/features/booking-audit/lib/service/BookingAuditTaskerProducerService.ts`. Extend its typed actions, registry and translated history for added, replaced, removed and reused. Resolve actor email via the authorized principal or the attendee identified by the presented link. Mark link-based attribution as such. Keep contributor attribution separate when another link holder changes the file.

**Alternatives considered.** Creating another webhook sender or an independent audit table duplicates delivery and actor rules. Logging raw import URLs or exception bodies can expose private share credentials.

### Rollout and measurement

**Decision.** Register booking-attachments in `packages/features/flags/config.ts` and seed an operational Feature row using existing migrations as precedent. Evaluate the effective owner/team flag for anonymous booking flows and all write paths. Retain cleanup and authorized existing-file access during a rollout pause. Use admin controls and explicit cohort enablement for the 9 February 2027 beta. Ship the GA default on 16 March 2027 in v6.4, preserving explicit operator overrides. Old bookings begin with empty collections.

**Rationale.** Existing flag repositories and Settings → Admin → Flags support controlled rollout. Record import destination hostname, outcome/status, elapsed time and bytes through structured instrumentation using sanitized dimensions. Count usage by distinct event type and booking, resource downloads by successful copy retrieval, and median download duration from completed downloads. Calculate stored bytes from storage metadata. At GA + 60 days compare active event-type adoption and daily support-tag rates with the specified windows. Use authorized aggregate partner email follow-up counts for Fernwood's one-day measure.

**Alternatives considered.** Global date switches ignore instance choices. Retaining raw URLs, filenames or mailbox content in analytics is unnecessary for the specified outcomes.
