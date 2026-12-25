# Phase 0 Research: Email to Outline

All items below were open in the Technical Context; each is resolved.

## R1. Where the code lives
- **Decision**: New plugin `plugins/inbound-email`, registered with `PluginManager` (`Hook.API`, `Hook.Processor`, `Hook.Task`, `Hook.EmailTemplate`), only when a provider and inbound domain are configured. Models, policies and shared types stay in core.
- **Rationale**: Mirrors `plugins/slack` and `plugins/webhooks`; keeps the unauthenticated endpoints absent when unconfigured (FR-022, US5.5).
- **Alternatives**: Put everything in `server/routes/api` (always-mounted endpoints, larger core diff).

## R2. Inbound transport and authenticity
- **Decision**: Two unauthenticated routes, `inboundEmail.ses` and `inboundEmail.mailgun`, that verify, record an `InboundEmail` row, enqueue `ProcessInboundEmailTask`, and return immediately.
  - **SES/SNS**: verify the SNS signature (SignatureVersion 1 and 2) with Node `crypto`; the `SigningCertURL` and `SubscribeURL` must be `https` and match `^sns\.[a-z0-9-]+\.amazonaws\.com(\.cn)?$` (all partitions) or an operator override list for test tooling; accepted only if the `TopicArn` account id is in the operator-authorized account list (account id rather than full ARN so region moves keep working), optionally narrowed by topic name. `SubscriptionConfirmation` is followed by a filtering `fetch` only after those checks. Certificates are cached in Redis by URL.
  - **Mailgun**: HMAC-SHA256 of `timestamp+token` with the webhook signing key, constant-time compare (`safeEqual`), timestamp within 24 h, token stored once in Redis with a 24 h TTL (`SET NX`).
- **Rationale**: FR-024 and SC-007; no SNS dependency needed, and a valid SNS signature alone is insufficient (account allow-list).
- **Alternatives**: `sns-validator` package (adds dependency and does not do account authorization or host patterns the way the spec needs).

## R3. Large messages
- **Decision**: SES: when the SNS content is absent/truncated, read the object named in the receipt action (`S3` bucket/key) with the existing S3 client, using credentials only for the configured bucket; enforce a max byte limit while streaming. Mailgun: fetch `message-url` with basic auth `api:<key>`, only to hosts that are `*.mailgun.net` or in an operator allow-list (relay support, FR-025), size-capped while streaming.
- **Rationale**: FR-025; credentials never leave authorized hosts.
- **Alternatives**: Refuse large messages (violates US5.4).

## R4. Sender authentication and attribution
- **Decision**: Parse provider-reported SPF/DKIM/DMARC verdicts into a normalized `{spf, dkim, dmarc}` record on every message. `verified = any(pass)`. If not verified, attribute to the address owner and treat replies as dropped. Never reject solely on failed checks.
- **Rationale**: FR-014, FR-021, FR-023, SC-008.

## R5. Page creation and append
- **Decision**: Create pages with `documentCreator` (publish into collection, top level) after converting HTML with `DocumentConverter`/`HtmlPreprocessor` (plain text fallback). Append converts to Prosemirror nodes, wraps in a heading (date and subject) section, then under a document row lock applies via `DocumentHelper.applyToState` with `withTrailingNode`, and creates a revision/event. Existing nodes are untouched; appends bypass edit permission but require `read` (FR-012/013). Not-appendable (archived, template, deleted, unreadable) falls through to new page with no distinguishing signal.
- **Rationale**: AGENTS.md rules on collaborative state; FR-011..013.
- **Alternatives**: Calling `documents.update` with `append` (requires update permission, wrong for read-only logs).

## R6. Reply quote and signature stripping
- **Decision**: In-repo `QuoteStripper` helper: cut at the first match of common reply markers (`On … wrote:`, `-----Original Message-----`, `From:/Sent:` header blocks, localized variants, a `> ` quoted block, the standard `-- ` signature delimiter, and Outlook's HTML `#divRplyFwdMsg`/`blockquote` containers); prefer the HTML part when present, convert with the comment parser. Unit-tested against a fixture corpus.
- **Rationale**: The spec assumed an existing library, but none is in `package.json`. A small tested helper avoids an unvetted dependency. If the implementer prefers a library (e.g. a reply-parser package), it can replace the helper behind the same interface.
- **Alternatives**: Add `email-reply-parser`/`planer` dependency.

## R7. Reply token
- **Decision**: `reply+<base64url(threadId)>.<hmac>` where threadId is the parent comment id (or the comment id for a top-level comment) and the HMAC is truncated SHA-256 keyed from `env.SECRET_KEY` with a purpose string. Same for all recipients. Verified with constant-time compare; no DB storage.
- **Rationale**: FR-019 (unforgeable, shared across recipients, derived not stored). The local part stays within 64 chars (UUIDs encoded compactly as 22 chars plus 16-char tag).
- **Alternatives**: Stored per-recipient tokens (contradicts the shared-token requirement).

## R8. Linked image copying and SSRF
- **Decision**: Copy images with the existing filtering `fetch` (private ranges refused; `ALLOWED_PRIVATE_IP_ADDRESSES` honored only when `!env.isCloudHosted`), image mime sniffing, per-image and total caps, timeouts, redirect revalidation via the agent. Failures leave the link. Existing `TextHelper.replaceImagesWithAttachments` is reused where it satisfies these limits.
- **Rationale**: FR-007/008, SC-007. The existing allow-list env var already matches the operator allow-list requirement.
- **Alternatives**: Reuse OIDC discovery outbound settings (rejected in spec).

## R9. Original message storage
- **Decision**: New `AttachmentPreset.InboundEmail` with private ACL, stored through the normal `Attachment` model linked to the document. Retrieval via a new authenticated endpoint `collectionEmails.original` that authorizes `read` on the document and returns a short-lived signed redirect/stream. No public ACL, no stable unauthenticated URL. The document attachment is deleted with the page.
- **Rationale**: FR-009/010; PRD suggestion of avatar-preset storage rejected.

## R10. Idempotency, retries and loops
- **Decision**: Unique index on `(provider, messageId, recipient)` in `inbound_emails`; a duplicate insert short-circuits. Task retries via the existing task framework with backoff, max 3 attempts; terminal failures set outcome Failed. Automated senders detected via `Auto-Submitted`, `X-Auto-Response-Suppress`, `Precedence: bulk/junk/list`, null return-path, and common subjects/senders; they never receive confirmations.
- **Rationale**: FR-026, edge cases.

## R11. Settings, gating, observability
- **Decision**: Env vars `INBOUND_EMAIL_PROVIDER` (`ses`|`mailgun`), `INBOUND_EMAIL_DOMAIN`, SES `INBOUND_EMAIL_SES_ALLOWED_ACCOUNTS` (+ optional bucket/region), Mailgun `MAILGUN_API_KEY`, `MAILGUN_WEBHOOK_SIGNING_KEY`, `INBOUND_EMAIL_ALLOWED_FETCH_HOSTS`. Team preference `TeamPreference.InboundEmail` (default true). Cloud rollout flag read from env (`INBOUND_EMAIL_ENABLED_TEAMS`-style or the repo's existing flag mechanism if one is found at implementation; none was found for server flags). Structured logs include provider request id and Message-ID; counters via existing metrics (`Metrics`).
- **Rationale**: FR-022, FR-027, FR-030.

## R12. Client and UI
- **Decision**: Reuse existing patterns: `CollectionMenu` "Copy email address" action, a footer component on the Overview tab, a collection settings section for manage controls and "Recent messages", a document header attribution driven by `sourceMetadata.email`, and a "View original message" item in `DocumentMenu`.
- **Rationale**: US3/US6, FR-003, FR-017.

## Post-design constitution re-check
Two items were tightened by design: (1) original message access moved behind an authenticated endpoint (R9) rather than a presigned preset URL; (2) append target resolution returns an identical fallback for missing, archived and unreadable pages (R5) so no information leaks. No gate fails.
