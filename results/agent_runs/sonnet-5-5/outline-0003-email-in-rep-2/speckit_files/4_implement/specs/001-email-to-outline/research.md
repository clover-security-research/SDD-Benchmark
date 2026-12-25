# Research: Email to Outline

All items that were open in Technical Context are resolved below.

## R1. Where the code lives
- **Decision**: New plugin `plugins/inbound-email`, registered with `PluginManager` (`Hook.API`, `Hook.Task`). Plugin is inactive when no provider env is set.
- **Rationale**: Matches how `webhooks`, `slack`, `email` are built; keeps the feature optional and removable. Core only gets data-model and policy extensions.
- **Alternatives**: Putting routes under `server/routes/api` (rejected: feature is provider-specific and optional).

## R2. Provider ingest and fast response
- **Decision**: Webhook handlers verify authenticity, store nothing but a queue job carrying the raw payload (bounded), and return 200. A `ProcessInboundMessageTask` does parse, authorize and file. Idempotency uses a Redis `SET NX` key and a unique DB index on (address, Message-ID) in `inbound_messages`.
- **Rationale**: FR-026/FR-030; matches existing queue conventions (`BaseTask`, attempts 3, backoff).
- **Alternatives**: Process inline (rejected: providers time out and retry).

## R3. SES signature verification
- **Decision**: Implement SNS signature v1/v2 verification with Node `crypto`. Require `SigningCertURL` to be `https`, port 443, host matching `sns.<region>.amazonaws.com` (and `.amazonaws.com.cn`, other partition suffixes), no userinfo, path ending `.pem`. Fetch the cert through the SSRF-filtered agent, cache by URL. Reject unless `TopicArn` is in `INBOUND_EMAIL_SES_TOPIC_ARNS` (comma list so multi-region moves work). A test double host is accepted only when `INBOUND_EMAIL_SES_ALLOW_TEST_CERT_HOSTS` explicitly lists it. `SubscriptionConfirmation` is followed only after the same checks, and `SubscribeURL` must be on the same verified SNS host family.
- **Rationale**: FR-027, SC-007. Departs from the PRD, which trusted the message's cert URL and any topic.
- **Alternatives**: `sns-validator` npm package (rejected: adds a dependency and does not do topic binding; the check is ~80 lines).

## R4. Mailgun verification
- **Decision**: HMAC-SHA256 of `timestamp + token` with the signing key, `timingSafeEqual`; reject timestamps older than 24 h (and more than a few minutes in the future); record the `token` in Redis for 24 h to drop replays.
- **Rationale**: FR-028.

## R5. Externally stored messages
- **Decision**: SES S3 action and Mailgun `message-url` are fetched only if the URL host matches `INBOUND_EMAIL_FETCH_ALLOWED_HOSTS` (exact hosts or `*.suffix`) or the built-in provider hosts (Mailgun regional `api.mailgun.net` / `api.eu.mailgun.net`; S3 `*.amazonaws.com`). Credentials (Mailgun API key, AWS credentials) are attached only for the provider's own hosts; operator relay hosts get an optional separate `INBOUND_EMAIL_FETCH_AUTH_HEADER`. Redirects are not followed across hosts; body streamed with a hard byte cap. Uses the SSRF agent, with `ALLOWED_PRIVATE_IP_ADDRESSES` honored for operator relays.
- **Rationale**: FR-029. Corvid's self-hosted relay works through the allow list.

## R6. Address and token format
- **Decision**: Token = 10 chars from `[a-z0-9]` generated with `crypto.randomInt` (≈51.7 bits). Stored unique-indexed. Local part is `<collection slug>-<token>`; resolution looks up by token only (the last 10 chars after the final `-`), so renames and slug mismatches never matter. Plus-addressing: split the local part on the first `+`; the suffix is the page id (10 chars) or a slug whose trailing 10 chars are the urlId. Case-insensitive; also handles providers that rewrite the local part's case.
- **Rationale**: FR-001/FR-004; spec Edge Cases. The `+` form depends on the provider/domain preserving sub-addresses, which SES receipt rules and Mailgun routes do.
- **Alternatives**: Embedding the collection id (rejected: guessable, leaks identity).

## R7. Reply text stripping (previously unknown)
- **Decision**: Small in-plugin helper `replyText.ts`: prefer the text/plain part; cut at the first of: `On … wrote:` (multi-language variants for the supported locales), `-----Original Message-----`, `From:/Sent:/To:` header blocks, lines starting with `>`, and a `-- ` signature delimiter; then trim. For HTML-only mail, strip `blockquote`, `.gmail_quote`, `.yahoo_quoted`, `#divRplyFwdMsg`, `#appendonsend` before conversion. Mobile signature lines ("Sent from my iPhone") are removed.
- **Rationale**: No reply parser exists in the repo (searched `server`, `shared`, `plugins`, `package.json`); a small tested helper avoids a new dependency. Spec Assumptions state existing reply-text parsing is reused "as is", but none exists, so this is the minimal addition and is flagged in tasks as a new deliverable.
- **Alternatives**: `planer` / `talon` port (rejected: maintenance and dependency weight).

## R8. Thread token
- **Decision**: The local part is `reply+<threadId>.<mac>`, where `threadId` is the root comment UUID without dashes and `mac` is the first 16 bytes of `HMAC-SHA256(SECRET_KEY, "inbound-reply:" + threadId)`, base32-encoded lowercase. The MAC is identical for every recipient (FR-022); tampered or truncated tokens fail constant-time verification before any DB lookup.
- **Rationale**: Stateless (not stored, per Key Entities), verifiable in constant time, lookup is direct.
- **Alternatives**: Lookup table (rejected: spec says not stored); per-recipient tokens (rejected: FR-022).

## R9. Forged From address on replies (spec deferred to planning)
- **Decision**: Keep FR-020 (checks never block). For replies, additionally require that the matched sender is a user who *can currently comment* (FR-023), record SPF/DKIM/DMARC in the log, and when DMARC is reported `fail` and the sender differs from the original notification recipient set, still post but mark the log row `flagged`. No hard block, so groups and transport rules keep working. No confirmation is sent for replies, so mitigation relies on the thread being visible to its subscribers and on the log.
- **Rationale**: Honors the spec constraint "must not break forwarded mail".

## R10. Comment notification reply address
- **Decision**: `BaseEmail` already supports `replyTo`. Comment email templates compute `replyTo` as the thread reply address when the feature is active for the team (provider configured and `TeamPreference.InboundEmail` true and cloud flag on), else fall back to existing behavior (`notification.actor.email` when readable). Existing `Message-ID` and `References` headers are untouched. The thread root is the parent comment id if present, else the comment id.
- **Rationale**: FR-021. The current `replyTo` is the actor's email; when the feature is on, the thread address replaces it (documented in contracts).

## R11. Creating and appending content
- **Decision**: Create via `documentCreator` with `publish: true`, `collectionId`, no parent, content from `DocumentConverter.htmlToProsemirror` (HTML) or paragraphs (plain text), `createdById` = sender (or address creator for viewers), `sourceMetadata` carrying email provenance. Append via a new command holding a row lock (`LOCK.NO_KEY_UPDATE`, `lock.of` Document) and `DocumentHelper.applyToState` after `withTrailingNode`, then `Revision`/events through existing `updateWithCtx` so activity, notifications and websockets match in-app edits (FR-034). Authorization for append uses `readDocument` only, plus a dedicated check for drafts/archived/deleted (treated as not found).
- **Rationale**: Follows AGENTS.md rules for replacing content on the server.

## R12. Sender identity for viewers and guests
- **Decision**: Resolve the From address to an active user by case-insensitive equality within the address's team. Authorize `readCollection` for the sender. If `createDocument` is allowed on the collection, `createdById` = sender; otherwise file as `CollectionEmailAddress.createdById` if that user is active and can create documents in the collection, else drop with reason `creator_unavailable`. `provenance.senderId` always stores the real sender for "Sent by … via email".

## R13. Images
- **Decision**: `cid:` images become `Attachment` rows (private ACL) and are rewritten to the attachment redirect URL. Remote `img src` URLs are fetched through a dedicated helper using the SSRF agent with `allowPrivateIPAddress` false and `allowIPAddressList` from `ALLOWED_PRIVATE_IP_ADDRESSES`, redirects re-validated by the agent, `imagesOnly` and size limits via `FileStorage.storeFromUrl`; failures leave the original link. Existing OIDC-style outbound settings are *not* used.
- **Rationale**: FR-007/FR-008.

## R14. Private storage of the original message and attachments
- **Decision**: Create all email-derived `Attachment` rows with `AttachmentPreset.DocumentAttachment` and private ACL tied to `documentId`. "View original message" is an API endpoint (`documents.emailOriginal`) that authorizes `read` on the document and returns a signed redirect (or streams) of the `.eml`; the URL is never stable-public.
- **Rationale**: FR-009/FR-010; departs from the PRD's public avatar preset.

## R15. Delivery log and retention
- **Decision**: `inbound_messages` table; `CleanupInboundMessagesTask` (CronTask, daily) deletes rows older than 30 days and the stored `.eml` for unfiled messages. For filed messages the `.eml` is an attachment of the page and is kept with the page.
- **Rationale**: FR-031/FR-032.

## R16. Rollout and observability
- **Decision**: `TeamPreference.InboundEmail` (default true) shown in workspace security/features settings; cloud gate through the existing feature-flag mechanism. Structured logs via `Logger` with `requestId` and `messageId`; counters/timings through the existing tracing/metrics helper (`server/logging/metrics`) named `inbound_email.{received,filed,dropped}` tagged by provider and reason.
- **Rationale**: FR-033, FR-036.

## R17. Dedupe of multiple recipients
- **Decision**: Collect all recipient addresses (To/Cc/Delivered-To/envelope recipients from the provider payload), keep those on the inbound domain, de-duplicate case-insensitively, process each once. Provider envelope recipient is authoritative for SES/Mailgun routes (handles BCC and group expansion).

## R18. Automated mail
- **Decision**: Detect `Auto-Submitted` ≠ `no`, `Precedence: bulk|junk|auto_reply`, `X-Auto-Response-Suppress`, empty or `<>` Return-Path. These may be filed but never receive a confirmation.
