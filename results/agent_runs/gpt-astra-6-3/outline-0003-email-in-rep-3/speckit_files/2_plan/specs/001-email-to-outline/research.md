# Phase 0 research

## Trust and routing

**Decision** — Use dedicated bounded Koa handlers ahead of generic body parsing. Select one configured adapter. Route by authenticated envelope recipient, then match one parsed From against active team users using lower-case equality. Reject duplicate From headers and automatic replies, DSNs and loops. Permit list forwarding.

**Rationale** — SNS signs its notification, whereas Mailgun’s timestamp/token signature alone does not bind every form field. Require trusted TLS delivery and restrict ingress to the configured provider or authenticated relay. Neither proof establishes mailbox ownership. Operators must protect From at their mail boundary.

**Alternatives considered** — Header To loses aliases. Mandatory passing SPF/DKIM/DMARC breaks legitimate forwarding. Wildcard mailbox matching violates identity requirements.

## Conversion and privacy

**Decision** — Use the existing mailparser dependency with streaming limits and preserved CID references. Follow server/converters/MimeArchiveConverter.ts for MIME mapping and documentImporter for HTML conversion. Stage private bytes before publication. Bind assets to the resulting document.

**Rationale** — Whole-message simpleParser buffering compounds image expansion. Standard attachments/redirect permits broader team access and cached redirects. Proxy protected bytes with current read checks, including previews.

**Alternatives considered** — Embedding remote URLs loses expiring images. Long-lived signed links bypass later revocation.

## Publication and recovery

**Decision** — Persist receipts before Bull dispatch. Use PostgreSQL uniqueness and a transaction for publication, activity, outcome and confirmation intent. Keep compact deduplication keys after history expiry. Use the sender for append attribution under a dedicated append-only command.

**Rationale** — Bull retries alone cannot serialize concurrent deliveries. A delegated creator may lack access to another collection. A narrowly scoped append preserves normal edit policies.

**Alternatives considered** — Replacing Markdown can lose concurrent Y.js changes. SMTP cannot guarantee exactly-once delivery after an ambiguous handoff. Use one durable send claim and reconcile uncertain handoffs without automatic replay.

## Notification integration

**Decision** — Resolve a shared root token in CommentCreatedEmail, CommentMentionedEmail and GroupCommentMentionedEmail at send time. Extract the comments.create command path for inbound use.

**Rationale** — BaseEmail already handles threading. Reusing Comment.createWithCtx preserves subscriber events.

**Alternatives considered** — Recipient tokens misattribute forwarded replies. Subject matching can cross threads. Use conservative plain-text quote and signature delimiters with client fixtures instead.

All design choices are resolved for planning.
