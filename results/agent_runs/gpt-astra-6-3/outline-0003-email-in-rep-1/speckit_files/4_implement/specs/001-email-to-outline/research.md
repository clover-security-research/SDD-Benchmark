# Phase 0 decisions

## Availability and identity

**Decision** Combine server-owned cloud cohort membership or validated self-host configuration with a default-on TeamPreference. Persist the generated local part across renames. Match the parsed From mailbox only after resolving the envelope destination to a team.

**Rationale** The existing feature middleware checks preferences alone. A shared predicate also covers workers and notification rendering. A forwarded notification identifies a discussion but says nothing about the respondent.

**Alternatives considered** Global email lookup mixes workspaces. Requiring passing SPF would exclude legitimate forwarding. Provider verification authenticates transport and leaves a residual risk of forged From headers, which operators must understand.

## Provider boundary

**Decision** Follow the Koa pattern in plugins/granola/server/api/granola.ts with separate validators. Use Node crypto for SNS signature verification and Mailgun HMAC, the installed AWS S3 client for objects and mailparser for bounded MIME streams. Choose Mailgun store-and-notify with authenticated retrieval of raw MIME.

**Rationale** Mailgun signs timestamp and token alone. Bind retries to the stored item, verify authoritative envelope metadata against the trusted provider or require a relay signature covering the full envelope and object digest. Fail closed when binding cannot be established.

**Alternatives considered** Parsed form fields lose original bytes. Arbitrary callback URLs risk exposing credentials. A second queue service adds no useful isolation.

## Durability

**Decision** PostgreSQL owns receipt, attempt count and outcomes. Use Bull BaseTask with four total attempts and exponential backoff, scheduleOptional after commit and a cron recovery scan. Keep opaque deduplication keys beyond diagnostics expiry.

**Rationale** BaseTask defaults to five attempts. Queue uniqueness alone cannot protect a committed write after a worker crash or replay after cleanup.

**Alternatives considered** Synchronous conversion delays acknowledgement. Redis-only locks expire independently of database commits.

## Content and permissions

**Decision** Adapt CID mapping from server/converters/MimeArchiveConverter.ts and use DocumentConverter.htmlToProsemirror. Keep private objects behind page-authorized streaming. Apply append operations to locked Yjs state. Use a narrow email command for the reader exception.

**Rationale** The ordinary attachment redirect allows broader team access and cacheable storage links. Ordinary document updates require editing privileges. Neither policy should be widened.

**Alternatives considered** HTML-to-Markdown round trips lose structure. Whole-page replacement from an earlier snapshot loses concurrent edits. Public or short-lived signed links survive revocation.

## Replies and receipts

**Decision** Resolve a random root token at send time. Use a tested line-based plain-text extractor with HTML quote and signature removal before text conversion. Suppress ambiguous quote-only messages. Use a durable confirmation record and idempotent transport where available.

**Rationale** All recipients share a root. Author identity comes from current membership. SMTP cannot guarantee exactly-once delivery across an uncertain acknowledgement. Mark uncertain sends for reconciliation without blind resend.

**Alternatives considered** Recipient tokens break forwarding. Retrying the filing job to resend a receipt risks duplicate content. No new runtime packages are assumed.
