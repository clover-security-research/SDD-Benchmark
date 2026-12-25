# Phase 0 decisions

## Identity and transport
**Decision** — Configure one provider and require independently authenticated sender evidence from a trusted upstream route. Bind an approved route to a verified mailbox assertion, for example a relay-signed assertion covering sender, recipient, timestamp and message digest. Strip externally supplied assertions at that boundary. Support Exchange, Groups and shared mailboxes through this arrangement.

**Rationale** — Provider signatures authenticate delivery. They cannot by themselves identify the person in From. A route without evidence fails closed.

**Alternatives considered** — Trusting From permits impersonation. Requiring all SPF, DKIM and DMARC checks to pass excludes legitimate forwarding.

## Intake and durability
**Decision** — Use a maintained SNS validator behind an allowlisted certificate loader, AWS SDK S3, Node signature primitives for Mailgun, existing streaming mailparser and Bull BaseTask. Save immutable bytes or a trusted durable locator before acknowledging. Retrieve raw MIME, never reconstruct it from parsed fields. Use PostgreSQL for uniqueness and pending work.

**Rationale** — Concurrent regional notifications and queue outages outlive a Redis job lock. A sweeper can recover committed work.

**Alternatives considered** — Synchronous conversion delays acknowledgment. Queue-only deduplication loses protection after job removal.

## Content and access
**Decision** — Reuse Outline HTML conversion, document commands and comment model events. Store private objects with contribution ownership and authenticated streaming.

**Rationale** — server/policies/attachment.ts uses owner/admin checks. Ordinary signed redirects can survive revocation. Use page authorization for every byte-serving route.

**Alternatives considered** — Generic upload links and public shares cannot guarantee current membership. Markdown concatenation risks losing editor structure and concurrent changes.

## Outbound mail
**Decision** — Resolve reply routing in template beforeSend and expose via replyTo. Use one durable confirmation intent per filing, retry only definite pre-acceptance failures and flag ambiguous sends for reconciliation.

**Rationale** — Existing Nodemailer headers preserve conversation threading. SMTP offers no atomic commit with PostgreSQL.

**Alternatives considered** — Retrying the filing on mail failure duplicates content. Blind SMTP retries risk duplicate confirmations. Exactly-once external delivery requires downstream idempotency or reconciliation.
