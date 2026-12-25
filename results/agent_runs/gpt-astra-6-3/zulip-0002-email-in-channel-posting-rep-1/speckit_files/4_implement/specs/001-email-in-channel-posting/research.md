# Phase 0 research

## Routing and trust

**Decision.** Provision a dedicated email-in domain with stable realm-specific hosts. Support shared hosts through a unique channel ID or reply lookup, requiring trusted tenant metadata for unmatched aliases. Require authenticated ingress to attest the exact From mailbox and original envelope. Fail closed without that capability.

**Rationale.** [Gateway setup](../../docs/production/email-gateway.md) supports local delivery and polling. Neither arbitrary MIME headers nor domain alignment proves mailbox ownership. The recipient checks in `zerver/lib/email_mirror_server.py` happen before queueing. Capture all gateway recipients before splitting and dispatch by domain before legacy validation.

**Alternatives considered.** Searching by sender crosses tenant boundaries. Overloading legacy local parts risks intercepting valid mirrors. Plain IMAP without authenticated sidecar metadata remains legacy-only.

## Sender and delivery

**Decision.** Use a dedicated email-only guest profile with channel grants and explicit billing exclusion. Use PostgreSQL to serialize duplicate receipts and commit delivery with the message. Use the existing Redis rate limiter with an idempotent receipt key.

**Rationale.** Message authors require a UserProfile. Guest permissions fit, but `corporate/lib/stripe.py:get_seat_count` can count guests. The five-second legacy MirrorWorker timeout and address logging are unsuitable for new events. Queue references and separate slow processing.

**Alternatives considered.** A shared bot loses attribution. A Redis lock alone cannot prove a send committed. Message-ID alone is sender-controlled.

## Notifications and content

**Decision.** Persist reusable recipient bindings. Convert one MIME alternative in a worker, preferring sanitized HTML for structure. Finish bounded image processing before sending.

**Rationale.** `zerver/lib/email_notifications.py` uses the first missed message for legacy replies. New grouped replies need the last included message and durable context. [Thumbnailing](../../docs/subsystems/thumbnailing.md) can run synchronously for small files, so invoke uploads off the ingress path. OutgoingSession in `zerver/lib/outgoing_http.py` uses Smokescreen in production. Its role header alone supplies no host authorization.

**Alternatives considered.** Expiring legacy tokens exclude old replies. Editing posts after download races user edits. A global proxy exception would broaden unrelated workers' access.

## Operational defaults

**Decision.** Treat EMAIL_IN_ENABLED as a deployment switch with a Cloud realm rollout list. Use a private store with expiry from receipt and an independent audit trail. Resolve the default review channel by name once on activation and pin its ID.

**Rationale.** Name reuse must never silently redirect mail. Audit and retry evidence must survive original deletion.

**Alternatives considered.** Logging MIME or retaining queue payloads as archives makes access and expiry difficult to enforce. No unresolved design questions remain.
