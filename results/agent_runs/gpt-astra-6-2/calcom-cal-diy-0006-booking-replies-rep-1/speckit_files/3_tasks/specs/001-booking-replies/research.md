# Booking Replies research

## Matching and outgoing mail

**Decision.** Allocate a unique random routing token when inserting a booking. For a legacy row, conditionally set the token while it is null and reread the winning value. Use Booking.id for the subject suffix. Store the actual RFC Message-ID for outgoing booking mail and relays before handoff. Apply a single booking-aware header policy across organizer, attendee, guest, seat and workflow mail, including scheduled sends evaluated at send time.

**Rationale.** Booking.uid and BookingSeat.referenceUid already identify different action scopes. Reusing either in Reply-To would distribute access material to forwarded recipients. The booking email manager and BaseEmail templates own lifecycle mail, while scheduled reminders require checking their independent dispatch paths.

**Alternatives considered.** A subject-only scheme loses continuity after subject edits. Globally modifying Nodemailer would affect unrelated account mail.

## Ingress and parsing

**Decision.** Give each source a separately configured adapter. Normalize envelope recipients and To/Cc, ordered RFC headers, parsed From, MIME parts, provider and delivery ID. Stream and discard attachment bytes. Use a reviewed MIME parser (proposed mailparser streaming API) for raw input, with dependency approval during implementation. Prefer text/plain, convert inert HTML to text, strip signatures and quote blocks before truncation and command detection. Suppress ambiguous quoted commands. Apply attachment notices after stripping. Use bounded streaming reads and suppress request body logging.

**Rationale.** The lockfile lacks a general MIME parser. Mailgun changes encoding when attachments are present. SendGrid request verification requires the original multipart bytes. Source credentials authorize ingestion only. [Mailgun route actions](https://documentation.mailgun.com/docs/mailgun/user-manual/receive-forward-store/receive-http) · [SendGrid Inbound Parse security](https://www.twilio.com/docs/sendgrid/for-developers/parsing-email/securing-your-parse-webhooks)

**Alternatives considered.** Implementing MIME manually would require handling nested multiparts, transfer encodings and charsets. Coupling acceptance to a selected provider would drop in-flight deliveries during migration.

## Identity and audience

**Decision.** Match normalized mailbox addresses against booking records, preserving plus tags and dots. Deliver ordinary mail only to recorded eligible destinations. Attribute unverified mail as claimed, including for forwarded aliases. Establish entitlement for commands via a single-use expiring confirmation bound to the specific command, booking, recorded mailbox and seat, or a fresh authenticated host action. Recheck all permissions at execution. A forwarded routing address, From header or provider authentication verdict never grants viewing rights. Use a mailbox challenge for guest views lacking participant-specific proof.

**Rationale.** A shared booking URL cannot distinguish hidden peers. Snapshot the permitted audience at posting and intersect it with current access and visibility on every read and delivery. This also prevents newly joined seats reading earlier private messages.

**Alternatives considered.** Email-domain authentication cannot prove a particular person's consent. Using current membership alone can expose old entries after settings change.

## State changes, retries and delivery

**Decision.** Share the booking cancellation and decision services with existing web callers. Persist command intent, expected state and unique operation ID before dispatch. Make the conditional transition, effect intents and reply outcome recoverable as one database operation. Key each external side effect by operation and effect target, reconcile provider results and retry only definite failures. Preserve existing behavior for callers without a reply operation ID.

**Rationale.** Booking.idempotencyKey applies to creation. BookingAudit.operationId has an ordinary index. Neither prevents repeating a refund, webhook or relay. BaseEmail swallows transport failures, so use an explicit acceptance result for reply delivery through the configured transport. Tasker logs task records, so worker payloads must contain only a receipt or outbox ID.

**Alternatives considered.** A completed boolean set after fan-out can resend to earlier recipients. SMTP cannot guarantee exactly-once receipt across an ambiguous disconnect. Persist a handoff claim before sending, mark uncertain sends for reconciliation and never automatically resend an uncertain handoff.

## Operations and rollout

**Decision.** Use PostgreSQL for transactional receipt, deduplication, recipient work and UTC quota. Register workers with the existing Tasker and use a scheduled sweep for stranded pending work and retention. Keep deployment credentials in server configuration. The selected provider drives setup guidance while independently authorized adapters continue accepting deliveries.

**Rationale.** Durable acceptance fits Mailgun's time budget without waiting for booking integrations. Derived aggregates survive the 30-day troubleshooting window.

**Alternatives considered.** An in-memory queue or counter would lose state on restart and diverge across replicas. A separate queue service adds a deployment dependency for self-hosters.
