# Phase 0 research

## Trust and parity

**Decision.** Separate claimed identity, delivery authentication and action authority. Use a private continuation to the canonical recorded mailbox for eligible commands. Require existing owner sign-in for decisions and existing participant cancellation access for cancellation. Bind the request to the exact actor, booking, seat and operation and revalidate at submission.

**Rationale.** The viewer bookings confirm handler covers both decisions and general booking access can be broader than ownership. BookingCancelService in packages/features/bookings/lib/handleCancelBooking.ts uses cancelledBy and distinguishes whole-slot cancellation by absence of a seat reference. Passing claimed fields would confer authority.

**Alternatives considered.** Provider credentials authenticate delivery only. Neither a shared token nor reported authentication results prove who wrote the reply. Copying the action handlers would drift on fees and workflows.

## Mail boundaries

**Decision.** Use parsed hosted payloads, the web app's node-html-parser for inert text extraction and a URL-only Python standard-library email parser at the direct MTA pipe. Keep domain logic in TypeScript. Use explicit booking context in packages/emails/email-manager.ts and templates/_base-email.ts, with a receipt-returning send path.

**Rationale.** The lockfile lacks a direct MIME parser. The base sender catches errors and loses transport results. Preassigning Message-ID before transport supports reply matching and delivery reconciliation.

**Alternatives considered.** A global transport rewrite affects unrelated mail. Regex parsing raw MIME mishandles nested parts. A new Node MIME dependency would require separate review.

## Durability and latency

**Decision.** Commit inbox and work atomically. Run a continuously supervised Yarn worker polling PostgreSQL every second with leased batches. Persist recipient effects and retry definite transient failures after 2, 8 and 32 seconds.

**Rationale.** packages/features/tasker/task-processor.ts logs payloads and schedules retries in minutes. The beta target needs short delays and body privacy. PostgreSQL already coordinates booking writes.

**Alternatives considered.** Inline fan-out threatens acknowledgement deadlines. In-memory queues lose work on restart. SMTP has no universal exactly-once guarantee. Quarantine uncertain sends for receipt reconciliation before retry, accepting possible missing delivery over duplicate mail.

## Audience and measurement

**Decision.** Use Booking.id as slot boundary and BookingSeat.referenceUid for seat resolution. Share one server projection across email, web and history. Count distinct accepted messages before fan-out.

**Rationale.** BookingSeat maps one attendee to a booking. EventType.seatsShowAttendees defaults false. SecondaryEmail.emailVerified distinguishes verified aliases. BookingAudit survives booking deletion.

**Alternatives considered.** Event-wide threads mix slots. Client filtering leaks counts and raw data. Per-recipient quotas would exhaust a workshop's allowance in a few posts.
