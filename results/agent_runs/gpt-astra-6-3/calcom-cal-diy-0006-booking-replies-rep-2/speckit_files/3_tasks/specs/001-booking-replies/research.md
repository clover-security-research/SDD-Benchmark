# Phase 0 research — Booking Replies

## Mail boundaries and parsing

**Decision.** Decorate booking mail in packages/emails/email-manager.ts and templates/_base-email.ts before test capture or transport. Pass explicit booking and recipient context through reminder and workflow senders that bypass this path. Allocate the token atomically on first use and reserve outgoing Message-ID before sending. Use the existing transport with an explicit outcome for tracked sends.

**Rationale.** BaseEmail can catch a transport error and return success. Only a recorded acceptance can complete an outbox send. SMTP cannot guarantee exactly once after a lost acknowledgement. Hold ambiguous sends for transport-log reconciliation by Message-ID and release only on confirmed nonacceptance. Require this operational capability before rollout.

**Alternatives considered.** A global SMTP rewrite would affect unrelated mail. Blind retries or relying on Message-ID deduplication can duplicate deliveries.

## Ingress and scheduling

**Decision.** Use separate Node handlers with bounded streaming reads, provider-specific authentication and a local MTA pipe. Propose mailparser's streaming API for raw MIME subject to dependency approval. Drain attachments without storing them, prefer text, and use inert HTML-to-text conversion for HTML-only parts. Normalize forwarded wrappers, common quote markers and signature delimiters before parsing commands. Preserve author-written text above history. Suppress commands when new text cannot be distinguished safely.

**Rationale.** Hosted formats differ and direct mail needs MIME decoding. Tasker logs task data and uses fixed retry intervals. Persist restricted inputs separately, enqueue IDs only and schedule due attempts explicitly with a database sweeper for lost wakeups.

**Alternatives considered.** Hand-written MIME splitting loses encoded or nested parts. A public direct-mail URL would require a separate trust mechanism. Synchronous fan-out jeopardizes the acknowledgement deadline.

## Identity and scope

**Decision.** Treat recognized From as distribution identity only. Bind action verification to a specific saved attempt and recorded mailbox. Use existing authenticated owner or participant-specific booking access for views, supplement ambiguous shared links with mailbox verification. Use Booking.id for the numeric suffix and conversation key, BookingSeat.referenceUid for individual scope.

**Rationale.** The public booking loader resolves seat references but a query email cannot prove identity. handleCancelBooking uses organizer email in authority decisions. Derive its inputs exclusively from verified records. A shared booking ID isolates different occurrences even when event type and host coincide.

**Alternatives considered.** SPF/DKIM results, routing tokens and forwarded numbers cannot prove actor rights. Separate seat threads prevent the workshop discussion.

## Durable processing and reporting

**Decision.** Keep physical receipts separate from canonical mail, audience entries, action attempts and recipient work. Use a unique normalized RFC Message-ID with a secondary content fingerprint for missing IDs. Require providers to retain original headers. Quarantine conflicting reuse. For indistinguishable ID-less copies choose deduplication and record the ambiguity.

**Rationale.** Provider event IDs change during migration. Distinct identical messages without distinguishing headers cannot always be separated. Durable keys outlive troubleshooting retention.

**Alternatives considered.** Cache-only deduplication loses retry state. A single log table couples conversation retention to operational deletion.
