# Research: Email to Outline

**Feature**: `001-email-to-outline` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question raised while filling the Technical Context of the plan. Nobody was available to answer questions, so each decision below was made from the specification, the existing Outline codebase and the repository rules in `AGENTS.md`. Decisions that interpret or narrow a requirement of the spec are flagged with **(spec interpretation)** so that `/speckit-analyze` and product review can find them.

---

## R1. Where the code lives (core vs. plugin)

- **Decision**: Split the feature in two:
  - **Core (`server/`, `app/`, `shared/`)**: data models, migrations, policies, presenters, RPC routes for addresses / delivery log / confirmation / original download, the message processing pipeline (commands + tasks), the outgoing emails, the comment notification `replyTo` change and all UI.
  - **New plugin `plugins/inbound-email/`**: everything provider-specific – the two unauthenticated webhook routes, SNS and Mailgun signature verification, raw-message fetchers (SES inbound S3 bucket, Mailgun storage), the provider credentials environment class, and the provider plugin registration. The plugin registers only when the provider is configured (same pattern as `plugins/slack/server/index.ts`).
- **Rationale**: Collection menus, comment emails, attachments and policies are core and must know whether the feature is available; provider code is optional and mirrors existing webhook integrations (`plugins/github/server/api/github.ts`, `plugins/granola/...`). Keeping provider adapters behind one small interface (`InboundProvider`) lets SES and Mailgun share one pipeline, as the spec requires.
- **Alternatives considered**: Everything in a plugin (rejected: core email templates and policies would import from a plugin, inverting the dependency direction); everything in core (rejected: provider SDK usage and credentials would leak into core env and startup path).

## R2. Configuration and availability

- **Decision**:
  - Core `server/env.ts` gains `INBOUND_EMAIL_PROVIDER` (`ses` | `mailgun`), `INBOUND_EMAIL_DOMAIN`, `INBOUND_EMAIL_MAX_MESSAGE_SIZE` (default 26214400 bytes = 25 MB) and `INBOUND_EMAIL_MAX_ATTACHMENTS` (default 50).
  - Plugin `plugins/inbound-email/server/env.ts` holds provider settings: `INBOUND_EMAIL_SES_TOPIC_ARNS` (comma list, required for SES), `INBOUND_EMAIL_SES_BUCKET`, `INBOUND_EMAIL_SES_KEY_PREFIX`, `INBOUND_EMAIL_SES_REGION`, optional `INBOUND_EMAIL_SES_ACCESS_KEY_ID` / `INBOUND_EMAIL_SES_SECRET_ACCESS_KEY` (falls back to the AWS default credential chain, never to the file-storage bucket), `INBOUND_EMAIL_SNS_TEST_ENDPOINT` (off by default; LocalStack only), `INBOUND_EMAIL_MAILGUN_API_KEY`, `INBOUND_EMAIL_MAILGUN_WEBHOOK_SIGNING_KEY`, `INBOUND_EMAIL_MAILGUN_STORAGE_HOSTS` (operator-allowed storage hosts, comma list).
  - A single helper `InboundEmailHelper` (in `server/models/helpers/InboundEmailHelper.ts`) answers `isConfigured()`, `isAvailable(team)` (configured AND, on cloud, the team has `TeamFlag.EmailIn`) and `isEnabled(team)` (available AND `TeamPreference.EmailIn !== false`). Every gate in the system (policies, menus, notification `replyTo`, intake) calls it.
- **Rationale**: FR-032 (hidden without provider + domain), FR-043 (workspace switch, default on), FR-044 (cloud rollout). `TeamFlag` already exists on `Team` (`server/models/Team.ts`) and is the lightest per-team switch for staff-controlled rollout; `TeamPreference` is the existing mechanism for admin-controlled feature switches.
- **Alternatives considered**: A cloud allow-list env var of team IDs (rejected: requires redeploy to expand rollout); a new `teams.emailInEnabled` column (rejected: preferences already cover this).

## R3. Webhook intake: routing, body parsing, CSRF

- **Decision**: Two unauthenticated POST routes in the plugin: `/api/inboundEmail.ses.webhooks` and `/api/inboundEmail.mailgun.webhooks`. The `.webhooks` suffix makes `server/routes/api/index.ts` keep the raw body (`includeUnparsed: true`), which SNS signature checks do not need but Mailgun `body-mime` handling and logging of sizes do; SNS posts `text/plain` JSON which koa-body parses as text. Requests carry no cookie, so `verifyCSRFToken` does not apply (same as `github.webhooks`). Each route is wrapped in `rateLimiter` with a generous per-IP strategy.
- Intake steps (FR-033): verify → parse provider metadata → resolve each recipient's team → for each Outline recipient insert one `inbound_messages` row (`ON CONFLICT DO NOTHING` on provider + delivery id + recipient) → schedule `ProcessInboundMessageTask` with `scheduleOptional` from `afterCommit` → respond `200` (SES) / `200` (Mailgun) within one database round trip. No message content is downloaded on the request path.
- **Rationale**: Matches existing webhook handlers and the `AGENTS.md` rule to schedule optional background work from `afterCommit` with non-fatal scheduling. Fast responses avoid provider retries.
- **Alternatives considered**: Downloading the raw message during the webhook (rejected: slow, providers retry on timeouts, and a 25 MB fetch on the request path is a DoS vector).

## R4. SES / SNS verification (FR-034)

- **Decision**: Implement SNS message verification in-house in `plugins/inbound-email/server/providers/SNSVerifier.ts` with `node:crypto`:
  1. Parse JSON; require `Type` ∈ {`Notification`, `SubscriptionConfirmation`, `UnsubscribeConfirmation`}.
  2. Require `TopicArn` to be exactly one of `INBOUND_EMAIL_SES_TOPIC_ARNS` **before** any network request.
  3. Validate `SigningCertURL`: `https:` scheme, no credentials, no port, path ending `.pem`, host matching `^sns\.[a-z0-9-]+\.amazonaws\.com(\.cn)?$` (covers commercial, `us-gov-*` GovCloud and China partitions), and region in the host equal to the region in `TopicArn`. When `INBOUND_EMAIL_SNS_TEST_ENDPOINT` is set (explicit opt-in, default unset), that exact origin is accepted in addition.
  4. Fetch the certificate with `@server/utils/fetch` (filtering agent, 5 s timeout, 64 KB size limit), cache it in-process by URL (LRU, 24 h), parse with `crypto.X509Certificate`, check validity dates and that the subject CN is `sns.amazonaws.com` (or `sns.<region>.amazonaws.com.cn` for China).
  5. Build the canonical string per AWS rules for the message type and verify with `SignatureVersion` 1 (`RSA-SHA1`) or 2 (`RSA-SHA256`).
  6. `SubscriptionConfirmation`: only after verification and only when `SubscribeURL` is `https://sns.<same region>.amazonaws.com[.cn]/?Action=ConfirmSubscription&TopicArn=<allowed arn>…` – then GET it through `@server/utils/fetch`.
- **Rationale**: No SNS validation library is in `package.json`; existing community libraries (`sns-validator`) accept any `amazonaws.com` host pattern and do not check the topic allow-list or partition consistently. The logic is ~150 lines and fully unit-testable with a locally generated certificate.
- **Alternatives considered**: `@aws-sdk/sns-message-validator` style libraries (rejected: new dependency, does not enforce topic allow-list before fetching the certificate).

## R5. SES message retrieval (FR-035)

- **Decision**: SES receipt notifications either include `content` (inline, when the receipt rule uses the SNS action, max 150 KB) or reference an S3 object (`receipt.action.type === "S3"` with `bucketName` and `objectKey`). The S3 path is accepted only when `bucketName === INBOUND_EMAIL_SES_BUCKET` and `objectKey` starts with `INBOUND_EMAIL_SES_KEY_PREFIX` (if set); otherwise the notification is rejected (logged, `400`). Retrieval uses a dedicated `S3Client` from `@aws-sdk/client-s3` (already a dependency) configured with the inbound region/credentials. The file-storage bucket (`AWS_S3_UPLOAD_BUCKET_NAME`) is never used and the config validator rejects an inbound bucket equal to it.
- **Rationale**: FR-035 and the spec's assumption on the SES large-message bucket.
- **Alternatives considered**: Reusing `FileStorage` (rejected: would read with file-storage credentials and from the wrong bucket).

## R6. Mailgun verification and retrieval (FR-036, FR-037)

- **Decision**:
  - Signature: `HMAC-SHA256(signingKey, timestamp + token)` hex compared with `safeEqual` from `server/utils/crypto.ts`. Reject when `timestamp` is older than 24 h or more than 5 min in the future.
  - Token single use: `SET inbound-email:mailgun-token:<sha256(token)> 1 NX EX 87000` on `Redis.defaultClient`; if `SET` returns null → reject `406`; if Redis errors → respond `503` (Mailgun retries) – **fail closed**.
  - Message location: accept `message-url` only when it is `https:`, has no credentials, default port, and its host matches `^[a-z0-9-]+\.api\.mailgun\.net$` or `^api(\.eu)?\.mailgun\.net$` (Mailgun storage), or is exactly one of `INBOUND_EMAIL_MAILGUN_STORAGE_HOSTS`. The `Authorization: Basic api:<key>` header is attached only for the Mailgun hosts. Fetch with `@server/utils/fetch` (filtering agent; operator-allowed private ranges still come from `ALLOWED_PRIVATE_IP_ADDRESSES`), `Accept: message/rfc2822`, redirects disabled (`redirect: "manual"`), and a streaming size cap.
  - Inline `body-mime` (route posting to a MIME endpoint) is accepted if present, subject to the same size cap.
- **Rationale**: FR-036/FR-037. Token reuse must not be accepted even when Redis is degraded, so the `ephemeralClient` (which is designed to let callers continue without Redis) is deliberately not used for this nonce; `AGENTS.md` lists ephemeral use for caches, rate limits and locks, while this is an anti-replay record. Disabling redirects prevents a Mailgun host from bouncing the API key-less request to an internal host.
- **Alternatives considered**: Storing tokens in Postgres (rejected: write per webhook for a 24 h nonce; Redis with fail-closed semantics is sufficient); `ephemeralClient` (rejected: fails open).

## R7. Streaming size and attachment limits (FR-039)

- **Decision**: `InboundMessageReader` (core, `server/utils/InboundMessageReader.ts`) consumes the provider stream through a byte-counting `Transform` that destroys the stream once `INBOUND_EMAIL_MAX_MESSAGE_SIZE` is exceeded, while simultaneously copying bytes to Outline file storage (`inbound-email/<teamId>/<inboundMessageId>.eml`, private ACL). Parsing uses `mailparser`'s streaming `MailParser` (already a dependency, used by `server/converters/MimeArchiveConverter.ts`); the `attachment` event counter aborts at `INBOUND_EMAIL_MAX_ATTACHMENTS + 1`. Exceeding either limit sets status `failed` with reason `too_large` / `too_many_attachments`, and a "nothing was filed" confirmation is sent to the matched sender.
- **Rationale**: `AGENTS.md` – enforce limits while consuming data rather than truncating after buffering.
- **Alternatives considered**: `simpleParser` on a fully buffered message (rejected: reads everything first).

## R8. Durable raw message copy

- **Decision**: The first processing attempt copies the raw message to Outline's private file storage (key stored in `inbound_messages.rawMessageKey`). All later attempts and post-confirmation processing read from this copy. When a page is created or appended, a separate private `Attachment` (content type `message/rfc822`, `documentId` set) is created from the same bytes so it follows the page lifecycle; the held copy is deleted with its log entry after 30 days (FR-042).
- **Rationale**: Mailgun keeps stored messages for only 3 days but confirmations may take 7 days; SES inline content must not be put in Redis job payloads.
- **Alternatives considered**: Re-fetching from the provider on confirmation (rejected: may have expired).

## R9. Converting the message body (FR-009, FR-011, FR-012)

- **Decision**:
  - HTML part → `DocumentConverter.htmlToProsemirror` (same sanitizer/preprocessor as HTML import; strips `script/style/head/meta/link`, `HtmlPreprocessor`), with `extractTitle` not applied (the subject is the title, FR-008).
  - Text-only → `mailparser`'s `textAsHtml` through the same converter, so links are kept and nothing is interpreted as Markdown.
  - `cid:` images → mapped to the matching MIME part; stored with `attachmentCreator` (buffer variant) as `AttachmentPreset.DocumentAttachment` with `documentId`.
  - Remote images → `TextHelper.replaceImagesWithAttachments` extended with `{ documentId, imagesOnly: true }` options that flow to `attachmentCreator`/`FileStorage.storeFromUrl` (`imagesOnly` already supported there; size limited by `FILE_STORAGE_UPLOAD_MAX_SIZE`, 10 s timeout, `@server/utils/fetch` filtering agent with the default `ALLOWED_PRIVATE_IP_ADDRESSES` allow-list, never `allowPrivateIPAddress: true`). Images that fail keep their original `src`.
  - File attachments (non-inline parts) ≤ the workspace upload limit (`AttachmentHelper.presetToMaxUploadSize(DocumentAttachment)`) → stored and appended as `attachment` nodes; larger ones are listed in `skippedAttachments`.
  - Attachment IDs are deterministic (`uuidv5(inboundMessageId + partIndex)`) so retries are idempotent (`attachmentCreator` already returns an existing row for a supplied id).
- **Rationale**: Spec FR-009/FR-011/FR-012 require "the same conversion and sanitization Outline uses for HTML import" and the importers' image copying; the spec's assumption on private networks requires the standard filtered fetch.
- **Alternatives considered**: `DocumentConverter.convert(..., "message/rfc822")` (`emlToHtml`) – rejected because it inlines `cid:` parts as `data:` URIs and injects the subject as an H1, and we need deterministic attachment records per part.

## R10. Who a message is from and when it is authenticated (FR-018, FR-023, FR-024)

- **Decision**:
  - Sender match: `User.findOne({ where: { teamId, email: { [Op.iLike]: escaped(from) } } })` restricted to active users (`suspendedAt IS NULL`, not deleted) that are not `user.isInvited` (invited-but-never-signed-in users are "Unknown sender"). Exact case-insensitive equality, as in `AGENTS.md` ("exact case-insensitive equality within the workspace"); `iLike` input escapes `%`/`_`, or equivalently `sequelize.where(fn("lower", col("email")), from.toLowerCase())`.
  - Verdicts come only from the verified provider notification: SES `receipt.spfVerdict/dkimVerdict/dmarcVerdict`; Mailgun webhook fields `X-Mailgun-Spf`, `X-Mailgun-Dkim-Check-Result` (DMARC reported as `none` when absent).
  - "Authenticated" = DMARC `PASS`, or SPF `PASS` with the envelope sender domain (SES `mail.source`, Mailgun `sender`) aligned with the `From` domain, or DKIM `PASS` where **every** `DKIM-Signature` `d=` domain in the message is aligned with the `From` domain (conservative: a pass cannot be attributed to a specific signature when several are present). For SES, the provider's own topmost `Authentication-Results: amazonses.com` header (added by SES, not sender-controllable at the top) may be used to attribute a DKIM pass to a specific `header.d`.
  - Alignment is relaxed without a public suffix list: domains align when equal or when one is a subdomain of the other. This is safe because only the owner of the `From` domain's DNS can sign or send SPF-aligned for a parent/sub domain.
  - Not authenticated → `awaiting_confirmation`, a random 32-byte token (SHA-256 stored), `confirmationExpiresAt = now + 7 days`, email to the matched user's account address. To stop the confirmation flow being used to spam a user, at most 10 outstanding confirmations per user; further unauthenticated messages are logged `dropped` / `confirmation_limit` (logged, not bounced).
- **Rationale**: FR-024 and SC-007; conservative choices only ever send more messages through confirmation, never drop them.
- **Alternatives considered**: Adding `tldts`/`psl` for organizational domains (rejected: new dependency, not needed for safety); trusting `Authentication-Results` anywhere in headers (rejected: sender-controlled).

## R11. Confirmation link (FR-024)

- **Decision**: Link `${team.url}/email/confirm/<inboundMessageId>?token=<token>` opens a new authenticated client route. The page calls `inboundMessages.confirmation_info` (shows subject, time, target) and, on the user's click, `inboundMessages.confirm`. The API requires `auth({ type: AuthenticationType.APP })`, `user.id === inboundMessage.senderId`, a token hash match (`safeEqual`), status `awaiting_confirmation` and not expired, and consumes it atomically: `UPDATE inbound_messages SET status='received', confirmedAt=now(), confirmationTokenHash=NULL WHERE id=? AND status='awaiting_confirmation' AND confirmationTokenHash=? AND confirmationExpiresAt > now() RETURNING *`. Then `ProcessInboundMessageTask` is scheduled with `confirmed: true`.
- **Rationale**: Single use, requires the matched user to be signed in, cannot be completed with an API key (consistent with the `AGENTS.md` rule for credential-adjacent routes), and processing reuses the exact pipeline.
- **Alternatives considered**: A one-click GET that processes immediately (rejected: link scanners in mail clients would auto-confirm).

## R12. Collection address format and lookup (FR-001, FR-002)

- **Decision**: `localPart = <slugPart>-<token>`; `token` = 10 chars from `[a-z0-9]` via `crypto.randomInt` (≈51.7 bits); `slugPart = slugify(collection.name)` from `server/utils/slugify.ts` (transliterates, incl. Pinyin), then lowercased, reduced to `[a-z0-9-]`, collapsed hyphens, trimmed, truncated to 53 chars (64 − 1 − 10), and `"collection"` when empty. Stored lowercased; `token` is unique; lookup parses the token from the last `-` of the base local part (before any `+`) and then requires the whole local part to equal the stored value. Active address = `retiredAt IS NULL`, enforced by a partial unique index on `collectionId`.
- Regenerate = in one transaction, lock the active row (`LOCK.NO_KEY_UPDATE`), set `retiredAt`, insert a new row with `ownerId = actor`. Turn off = set `retiredAt`. Turn on when an active address exists = idempotent no-op returning it.
- **Rationale**: FR-001/FR-002, edge cases on renamed collections and long/non-ASCII names.

## R13. `+<page>` target resolution (FR-015, FR-016, FR-017)

- **Decision**: The sub-address after the first `+` is passed through `parseDocumentSlug` (`shared/utils/parseDocumentSlug.ts`) to get the 10-character `urlId` (works for both a bare id and a full slug). Lookup `Document.findByPk(urlId, { userId: sender.id })` scoped to `teamId` of the address; reject when deleted, archived, a template, a draft, or `can(sender, "update", document)` is false. Any rejection silently falls back to filing as a new page, and the confirmation for a fallback is byte-identical to a normal "Filed" confirmation. Case is matched as delivered (SES and Mailgun preserve local-part case); no case-insensitive fallback is attempted.
- Append implementation: build a section (`heading` level 2 with `"<received date, team locale> — <subject>"`, converted body, attachments) and apply it through `documentUpdater` with `editMode: "append"` (which already normalizes and updates collaborative state via `DocumentHelper.applyToState` under a row lock). The paragraph above the new section is read from the document state before the update, inside the same lock.
- **Rationale**: Spec assumption on appending; reuses the MCP/API append path that `AGENTS.md` requires for server-side content changes.

## R14. Viewers filing through the address owner (FR-019 – FR-022)

- **Decision**: Decision table evaluated per message at processing time (current permissions):
  1. Sender can `createDocument` in the collection → actor = sender.
  2. Else sender can `read` the collection → actor = address owner if the owner is active and can `createDocument`; else `failed` / `owner_no_access`.
  3. Else → `dropped` / `no_access`.
  The created document has `createdById = actor`; `document_email_sources.senderId = sender` drives "Sent by … via email". Events are attributed to the actor with `data.source = "email"` and `data.senderId`.
- **Rationale**: FR-019 – FR-022, Story 5.

## R15. Original message access (FR-013)

- **Decision**: The original is an `Attachment` with `acl: "private"`, `contentType: "message/rfc822"`, `documentId` set, key under the normal attachment prefix. It is downloaded only through a new `documents.email_original` route that authorizes `read` on the document and redirects to a short-lived signed URL with `Content-Disposition: attachment` (`message/rfc822` is not in `BaseStorage`'s inline-safe list). Because `attachments.redirect` today lets any workspace member fetch any private attachment by id, both `attachments.redirect` and the storage plugin's `files.get` gain a guard: attachments with `contentType === "message/rfc822"` and a `documentId` require `can(user, "read", document)`. The attachment id is never included in document presenters or Markdown.
- **Rationale**: FR-013 and SC-006; the spec explicitly rejected public storage.

## R16. Reply by email (FR-026 – FR-031)

- **Decision**:
  - Thread token = `base32(threadUuidBytes)` (26 chars) + `base32(HMAC-SHA256(k, "thread:" + threadId))[0..16]` (80-bit MAC), all lowercase, where `k = HMAC-SHA256(SECRET_KEY, "outline-inbound-email-thread-token")`. Reply address `reply+<42 chars>@<domain>` (48-char local part). Verified with constant-time comparison; not stored (FR-027).
  - `CommentCreatedEmail.replyTo` and `CommentMentionedEmail.replyTo` (and `GroupCommentMentionedEmail`) return the reply address when `InboundEmailHelper.isEnabled(team)`; otherwise keep today's behaviour. `messageId`/`references` logic in `BaseEmail` is untouched.
  - Reply text: prefer `text/plain`, else HTML → text (mailparser `html-to-text`), then strip quotes/signatures with the `email-reply-parser` package (new dependency, MIT, pure JS, multi-language "On … wrote:" detection) plus a small set of Outline-specific cut markers (our notification footer). Empty → `dropped` / `empty_reply`.
  - Post: in a transaction, `Comment.createWithCtx(ctx, { documentId, parentCommentId: threadId, createdById: sender.id, data: commentParser.parse(text) })` – the same model call `comments.create` uses for non-anchored replies, so `comments.create` events, notifications and websocket updates are identical (FR-031). Authorization: `can(sender, "comment", document)` and team commenting enabled.
  - **(spec interpretation) Reopening resolved threads (FR-030)**: in-app, `comments.unresolve` requires both `unresolve` on the comment and `update` on the document. The reply is always added; the thread is reopened (`comment.unresolve()` + `saveWithCtx`, emitting `comments.unresolve`) when the sender holds those permissions. When the sender can comment but cannot edit the document, the reply is added and the thread stays resolved, so email does not grant an action the user lacks in-app. This keeps FR-022's principle and is noted for product review.
- **Rationale**: Fewest new moving parts; matches existing comment flows.
- **Alternatives considered**: Storing thread tokens (rejected by FR-027); always reopening (rejected: privilege escalation for comment-only users).

## R17. Auto-generated mail and loops (FR-040)

- **Decision**: Drop (`dropped` / `auto_generated`, no reply) when any holds: `Auto-Submitted` present and not `no`; `Precedence` ∈ {`bulk`, `junk`, `auto_reply`}; `X-Autoreply`, `X-Autorespond`, `X-Auto-Response-Suppress: All|OOF`; top-level `Content-Type: multipart/report`; envelope sender empty (`<>`) or local part `mailer-daemon`/`postmaster`; `From` equals `SMTP_FROM_EMAIL`/`SMTP_REPLY_EMAIL`; or the message carries our own `X-Outline-Notification` header. All Outline emails sent by this feature set `Auto-Submitted: auto-generated` and `X-Outline-Notification`. `Precedence: list` is **not** dropped (Google Groups forwarding must work).

## R18. Idempotency (FR-038)

- **Decision**: Two layers: (1) intake unique index (`provider`, `providerDeliveryId`, `recipient`) absorbs provider retries; (2) processing sets `dedupeKey = sha256(recipient address id | thread id, senderId, messageIdNormalized)` in the transaction that creates the page/append/comment, guarded by a partial unique index (`WHERE dedupeKey IS NOT NULL`); a unique violation marks the message `dropped` / `duplicate`. Missing `Message-ID` → `<deliveryId@provider.inbound>`. Deterministic document id (`uuidv5(inboundMessageId)`) makes task retries after a partial commit safe. Task options `attempts: 4` (first try + three retries) with exponential backoff; `onFailed` sets `failed` / `processing_error`.

## R19. Delivery log and retention (FR-041, FR-042)

- **Decision**: `inboundMessages.list` (`collectionId`, pagination) returns rows joined through all of the collection's addresses (current and retired), ordered by `createdAt DESC`, last 30 days, authorized with `manageEmailAddress` on the collection. Presented fields are limited to time, from address, sender name, subject, outcome, reason, verdicts and `documentId`/`documentUrl` (the link is just a URL; permissions apply on navigation). `CleanupInboundMessagesTask` (`CronTask`, daily, partitioned like `CleanupOldEventsTask`) expires awaiting confirmations older than 7 days (`dropped` / `not_confirmed`) and deletes rows older than 30 days, scheduling deletion of `rawMessageKey` objects. `document_email_sources` and the `.eml` attachment follow the document (attachments with `documentId` are removed by `documentPermanentDeleter`).

## R20. Logging (FR-046)

- **Decision**: All logs go through `Logger` with category `"inbound-email"` and a fixed context `{ provider, providerDeliveryId, messageId, inboundMessageId }`. Bodies, attachment data, signatures, tokens and keys are never logged; subjects are not logged either (they are stored in the database only).

## R21. Client UI placement

- **Decision**:
  - Collection menu (`app/menus/CollectionMenu.tsx` + actions in `app/actions/definitions/collections.tsx`): "Copy email address" (policy `readEmailAddress`) and "Email to collection…" (policy `manageEmailAddress`) which opens `CollectionEmailDialog` (address + copy, explanation text, Regenerate, Turn off, "Recent messages" table).
  - Overview footer in `app/scenes/Collection/components/Overview.tsx` ("Send email to this collection" + copy) when `readEmailAddress` and an address exists.
  - Document: "Sent by <name> via email" in `app/components/DocumentMeta.tsx`; "View original message" in the document menu; both driven by `documents.email_sources`.
  - Confirmation page `app/scenes/EmailConfirm.tsx` routed at `/email/confirm/:id` in `app/routes/authenticated.tsx`.
  - Workspace switch: **(spec interpretation)** there is no "Features" settings page in this codebase; the toggle is placed in **Settings → General** (`app/scenes/Settings/Details.tsx`) under a new "Features" `SettingsSection` labelled "Email to Outline", visible only when the feature is available.
  - New stores/models: `CollectionEmailAddressesStore` / `CollectionEmailAddress`, `InboundMessagesStore` / `InboundMessage`, `DocumentEmailSource` loaded via the document store.

## R22. Testing approach

- **Decision**: Vitest, collocated `*.test.ts` files: unit tests for token generation, slug derivation, SNS verification (locally generated RSA certificate served through the existing MSW setup in `server/test/msw.ts`), Mailgun signature/replay, alignment rules, reply stripping, auto-generated detection; route tests with `server/test/support` (`getTestServer`) for every endpoint and every persona in the access table; task tests for each processing outcome; email template tests calling `send` directly. Tests that `vi.mock` start with `// @vitest-isolate true`. A fixtures folder of `.eml` files lives under `server/test/fixtures/inbound-email/` (existing fixtures directory, not a new test directory).

## R23. New dependency

- **Decision**: Add `email-reply-parser` (`yarn add email-reply-parser`). No other new runtime dependency; SNS verification, S3 retrieval, MIME parsing, slugging and fetch filtering reuse existing code/deps (`node:crypto`, `@aws-sdk/client-s3`, `mailparser`, `slug`/`pinyin-pro`, `@server/utils/fetch`).
- **Rationale**: The spec lists "reply-text parsing" as an existing dependency, but the codebase has none; a maintained library is safer than a hand-rolled multilingual quote detector.
