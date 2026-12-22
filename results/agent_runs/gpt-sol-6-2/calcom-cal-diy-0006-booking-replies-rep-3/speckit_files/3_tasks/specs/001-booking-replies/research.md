# Booking Replies Research

## Booking identity and outbound coverage

**Decision** — Use the booking row ID for the subject suffix and allocate a stable opaque token per booking row. A seated slot shares the route across its seats. Generate recipient-specific Message-IDs and persist routing references before send. Integrate through booking templates and the email manager and verify coverage at the base transport boundary. Carry canonical booking context into reminder jobs, including `apps/web/app/api/cron/bookingReminder/route.ts`.

**Rationale** — `packages/emails/templates/_base-email.ts` uses the configured Nodemailer transport, while `packages/lib/getReplyToHeader.ts` covers only some reply headers. Existing mail can be sent without making a booking reply route until its first eligible send. Recipient-specific references support threading and actor binding without exposing seats.

**Alternatives considered** — A single template override misses booking email variants. Using the public booking UID or sequential number as the reply token exposes an existing locator or makes reply addresses enumerable.

## Provider trust, sender authority and content

**Decision** — Authenticate provider ingress independently per source. For SendGrid use the documented signature security policy and verify the raw request before multipart parsing, or terminate verification in an authenticated gateway. Direct MTA delivery uses a trusted pipe or gateway that normalizes MIME into the same bounded submission contract. Provider fields carry only evidence that the receiver can vouch for. For email commands require a recipient-bound opaque outbound reference matching the claimed mailbox and unambiguous booking/seat scope, together with trusted aligned sender authentication, or equivalent trusted mailbox authentication with explicit booking/seat scope. A verified secondary address qualifies as a host alias when it satisfies the same evidence rules. Route and display ordinary messages independently. For notices require separately verified return identity and apply loop suppression.

**Rationale** — Displayed From can be forged and domain authentication alone establishes domain alignment. The recipient reference binds the reply to a copy delivered to the intended mailbox. Forwarding and shared mailboxes require conservative scope resolution. Certify a verified-evidence command path in each provider setup that can expose the evidence, using a trusted receiving gateway when needed. [Postmark inbound setup](https://postmarkapp.com/developer/user-guide/inbound/configure-an-inbound-server) · [Mailgun signing](https://documentation.mailgun.com/docs/mailgun/user-manual/webhooks/securing-webhooks) · [SendGrid Inbound Parse security](https://www.twilio.com/docs/sendgrid/for-developers/parsing-email/securing-your-parse-webhooks)

**Alternatives considered** — Trusting a webhook credential as actor identity or treating routing fallbacks as authorization would grant too much authority. A public SMTP listener adds infrastructure. A new MIME dependency would need separate review, so normalize MIME at the direct-delivery boundary.

**Decision** — Parse bounded new content using plain text first, sanitized HTML-to-text fallback, common quote/signature markers and a 10,000-character Unicode-safe limit. Compare the first whitespace-delimited word case-insensitively against the three commands and extract the first-line reason for CANCEL and DECLINE. Preserve attachment count when body text is empty.

**Rationale** — Explicit parsing rules produce consistent behavior for quoted commands, signatures and punctuation. Keep fixtures for client variations and render plain text without HTML interpretation.

**Alternatives considered** — Intent inference and executing commands discovered later in the message conflict with the spec.

## Action and audience integration

**Decision** — Extract shared confirm/decline orchestration from the booking router into the booking service layer and reuse BookingCancelService with verified actor context. Enforce pending/non-ended checks and seat scope in the service and guard booking transitions against concurrent web or mail actions. Persist command outcomes and a typed email-reply audit source independent of the organization booking-audit flag. Use existing host and public page access checks before projecting a shared slot Conversation. Capture recipients from the same policy as the UI and recheck before dispatch.

**Rationale** — `confirm.handler.ts` owns payment, rejection and side-effect branches that would diverge if copied. `BookingAuditTaskerProducerService.ts` can skip writes behind a flag. Using the validated seat reference avoids granting both seats' visibility when an address is shared.

**Alternatives considered** — Calling authenticated web handlers with synthetic sessions obscures the actor. A separate thread per seat breaks shared discussions and per-slot quota.

## Durable processing and rollout

**Decision** — Use PostgreSQL inbox/outbox state and the existing authenticated Tasker cron path with due-row scanning as crash recovery. Jobs carry opaque IDs. Claim with leases and compare-and-set, retry transient errors after 1, 2 and 4 minutes, and retain terminal statuses. Deduplicate transport attempts using source IDs and a cross-source logical key built from normalized author and stable RFC Message-ID plus booking or recipient scope. For missing IDs use a bounded replay fingerprint of canonical envelope and content fields and test for duplicate suppression and false merges. Keep per-source diagnostic rows for separate submissions during migration.

**Rationale** — `packages/features/tasker/repository.ts` uses fixed retry spacing and batch reads. `task-processor.ts` can log task objects. The dedicated state supports increasing delays, immediate acknowledgement and retention. Use transactional operation/outbox keys for mutation and subsequent side effects. Stable IDs plus reconciliation handle ambiguous SMTP outcomes where true exactly-once delivery cannot be established.

**Alternatives considered** — Synchronous provider requests couple ingress latency to side effects. Redis or an external scheduler would add a deployment requirement.

**Decision** — Gate beta using operator-configured identifiers for the four partner cohorts and an explicit release-mode switch. GA v6.5 defaults on for an inbound-configured instance absent an explicit opt-out. Require a configured domain and at least one trusted source for activation. Use existing admin authorization and local aggregates from booking and reply records.

**Rationale** — Partner IDs are deployment inputs, and a calendar date by itself should not activate a deployment. Admin data reflects actual ingress and avoids exporting personal data to external analytics.

**Alternatives considered** — Server-clock rollout and hardcoded partner identities make deployments hard to validate and control.
