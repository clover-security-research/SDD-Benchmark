# Booking Replies research

## Booking-aware outbound mail (FR-001, FR-011, FR-014)

**Decision.** Compute reply metadata at send time from the canonical booking ID. Apply it when building booking-related Nodemailer payloads, including attendee, guest, organizer, request reminder and seat variants. Supply an explicit Message-ID and persist its booking, recipient and audience reference before handing mail to transport. Allow a single stable token to be allocated lazily with a unique constraint and a concurrent upsert. Read all four enablement gates for each send and each inbound delivery.

**Rationale.** The checkout constructs different payloads in `packages/emails/templates/` and dispatches them via `packages/emails/email-manager.ts`. The booking notification taskers live under `packages/features/bookings/lib/tasker/`. The global `_base-email.ts` also sends unrelated mail and has a separate test capture path. Booking-aware decoration before capture keeps live mail and fixtures consistent. A relay-specific sender needs an observable transport result because the base sender catches transport failures.

**Alternatives considered.** A global Reply-To would affect account mail. Matching only on subjects would lose renamed threads. Issuing a new address for each recipient would break the shared booking address requirement.

## Ingress and scheduling (FR-002–004, FR-012–016)

**Decision.** Mount separate source adapters with independently configured trust. Accept Postmark JSON, Mailgun form data, SendGrid multipart and local RFC 5322 mail. Stream and bound requests, discard attachment content, preserve counts and mail references, and retain only needed processing input. For direct delivery use a Postfix/Exim pipe helper and an operator-owned Unix socket or isolated local upstream. Restrict socket access to the mail service account. Keep that listener outside public routing. Normalize To and Cc, visible From and Message-ID, preserving trusted provider diagnostics separately. Prefer text/plain, convert HTML to inert text without fetching resources, remove quoted blocks and signatures, then truncate to 10,000 characters. Count omissions independently of truncation.

**Rationale.** Provider selection is an operator preference during migration. Authentication of each source is independent of that label. A queue receipt in PostgreSQL enables a rapid acknowledgement even when downstream SMTP or booking services are slow. Use a transaction for receipt and work intent, with lease recovery and increasing retry delays (one, five and fifteen minutes). Use only record IDs in task payloads. `packages/features/tasker/task-processor.ts` logs task objects and `packages/features/tasker/repository.ts` schedules fixed minimum intervals, so sensitive bodies and retry policy belong in the feature store. Direct MIME decoding needs a maintained streaming parser with malformed-input fixtures. Review and approve a direct parser dependency during implementation if the workspace lacks one.

**Alternatives considered.** Processing through to relay before acknowledgement ties provider deadlines to external systems. A public direct-mail endpoint gated by a caller-supplied header cannot establish local provenance. Requiring hosted queue infrastructure excludes on-premises deployments.

## Conversation scope and commands (FR-005–011)

**Decision.** Keep one conversation per booking row/slot. Snapshot the entry audience at creation and intersect it with current access on read, compose and delivery. Resolve thread parents from known per-recipient mail references or an explicit authorized parent in the compose form. Preserve the narrower audience on replies. For hidden sessions, a fresh host composition can broadcast explicitly. A host email with unresolved private-thread intent must not widen distribution. Render card links, roster and action controls per recipient. Match visible From to booking participants and verified owner addresses for correspondence. A shared token, message reference and sender address are insufficient evidence to perform an action. Complete sensitive commands through the existing authenticated owner or participant-specific action flow when independent authority is absent. Carry the inbound intent through completion to attribute audit and conversation results.

**Rationale.** `packages/prisma/schema.prisma` provides BookingSeat and EventType.seatsShowAttendees. `packages/features/bookings/lib/handleCancelBooking.ts` and `packages/features/bookings/lib/handleConfirmation.ts` are integration points for calendar, workflow and financial effects. Apply a common atomic state/seat claim across both web and email paths and preserve the services' actor-specific policy checks. Unique command and side-effect intent IDs prevent a worker retry or competing button click from independently applying the transition. Use a pending intent for step-up verification and recheck state, scope and deadlines on completion.

**Alternatives considered.** Reimplementing state transitions in an inbound handler would bypass booking policies. Trusting sender headers for writes would grant authority to forwarded or forged mail. Rebuilding historical audiences from the current roster could reveal formerly private questions.

## Delivery and measurement (FR-012, FR-016–017)

**Decision.** Reserve the UTC daily allowance once per logical message in a transaction with its conversation entry and recipient outbox records. Keep one delivery record per entry and normalized recipient. Preserve inbound logical identity across provider switches and redelivery. Use stable outbound Message-IDs, record accepted sends and correlate bounce reports privately. Distinguish definite retryable failures from ambiguous SMTP acceptance. Reconcile an ambiguous send with transport evidence before retrying it.

**Rationale.** SMTP can accept a message before the worker persists success. A database uniqueness constraint alone cannot establish exactly-once external delivery. Separate hourly counters by source and outcome from 30-day administrator diagnostics and booking-lifetime history. Capture adoption from distinct bookings and successful email-origin actions against totals over the same reporting window. Exclude automated traffic and duplicates from genuine-reply routing statistics.

**Alternatives considered.** Counting each recipient would exhaust a workshop's budget after a few broadcasts. Inferring adoption solely from short-lived logs would lose the beta comparison baseline.
