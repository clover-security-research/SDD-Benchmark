# Phase 0 Research: Email to Outline

**Feature**: `001-email-to-outline` | **Date**: 2026-12-21

Nobody was available to answer questions during planning. Every decision below was made from the specification and from reading the repository, and each is recorded with its rationale so it can be challenged later. Items marked **Verify** rest on provider behaviour that was recalled, not checked against provider documentation during planning. They must be confirmed against the provider's current documentation before the corresponding code is written.

## Codebase findings that shape the design

| Finding | Where | Consequence |
|---------|-------|-------------|
| `mailparser` is already a dependency and already parses `.eml` | `server/converters/MimeArchiveConverter.ts` | Reuse for MIME parsing. No new parser. |
| HTML import conversion is `DocumentConverter.htmlToProsemirror` | `server/converters/DocumentConverter.ts` | FR-013 and FR-014 reuse it unchanged. |
| Outbound fetches go through a filtering agent that validates every resolved address per connection, including redirects | `server/utils/fetch.ts`, `server/utils/requestFilteringAgent/` | FR-017 is built on it. The global `ALLOWED_PRIVATE_IP_ADDRESSES` allowlist must be explicitly disabled for email image fetches (R7). |
| `attachments.redirect` lets **any workspace member** open any private attachment, by design | `server/routes/api/attachments/attachments.ts` | Not sufficient for FR-019. Email attachments need a document-scoped rule (R8). |
| `storeFromUrl` supports `imagesOnly` (PNG, JPEG, GIF, WebP detected from bytes) but `attachmentCreator` only enables it for avatars | `server/storage/files/BaseStorage.ts`, `server/commands/attachmentCreator.ts` | Extend `attachmentCreator` with explicit `imagesOnly` and `maxUploadSize` options. |
| Webhook routes are any API route ending in `.webhooks`. They keep the raw body. CSRF is skipped for non-cookie requests | `server/routes/api/index.ts`, `server/middlewares/csrf.ts` | Inbound endpoints are `inboundEmail.ses.webhooks` and `inboundEmail.mailgun.webhooks`. |
| `validateWebhook` assumes one HMAC over the raw body in a header | `server/middlewares/validateWebhook.ts` | Fits neither SNS (RSA over selected fields) nor Mailgun (HMAC over `timestamp + token` in the body). Provider verifiers are new code. |
| Comment notification templates set `replyTo` to the actor's email when the recipient may see it. Threading headers are set by `BaseEmail` from the notification | `server/emails/templates/CommentCreatedEmail.tsx`, `BaseEmail.tsx` | FR-028 only changes `replyTo`. `messageId` and `references` are untouched. |
| Comment creation is `Comment.createWithCtx`, authorised by `comment` on the document. Reopening is `unresolve` on the comment | `server/routes/api/comments/comments.ts`, `server/policies/comment.ts`, `server/policies/document.ts` | FR-030 and FR-032 reuse both policies with the sender as actor. |
| Appending exists as `TextEditMode.Append` in `DocumentHelper`, ending in `withTrailingNode` and `DocumentHelper.applyToState` | `server/models/helpers/DocumentHelper.tsx` | FR-024 reuses the same state path so live editors merge the change. |
| `Document.findByPk` accepts a UUID, a 10-character `urlId` or a full slug | `server/models/Document.ts` | FR-021 lookup exists. Team, published, archived and deleted filters are added by the caller. |
| Team feature toggles are `TeamPreference` values with defaults, toggled in `app/scenes/Settings/Details.tsx`. Hidden per-team switches are `TeamFlag` | `shared/types/team.ts`, `shared/constants.ts`, `server/models/Team.ts` | FR-044 is a preference. FR-045 is a flag. |
| Audit events are a fixed list | `shared/utils/EventHelper.ts`, `server/types.ts` | FR-004 adds three event names. |
| `SourceMetadata` is stored on documents and revisions | `shared/types/attachments.ts`, `server/models/Document.ts`, `server/models/Revision.ts` | FR-020 extends it. No new document column. |
| Tasks retry 5 times with a 60 s exponential backoff by default. `jobId` deduplicates queued jobs. `CronTask` runs cleanups | `server/queues/tasks/base/BaseTask.ts` | FR-043 overrides `attempts` to 3. Log retention is a cron task. |
| Plugins can own API routes, tasks, email templates and environment, while models stay in `server/models` (see passkeys) | `plugins/passkeys/`, `plugins/github/server/env.ts` | Structure decision R1. |
| No reply or quoted-text parser exists in the repository | search of `server/`, `shared/`, `package.json` | The spec's assumption that reply-text parsing can be reused is wrong. A dependency is needed (R12). |
| The project constitution is an unfilled template | `.specify/memory/constitution.md` | `AGENTS.md` is used as the governing rule set. |

## Decisions

### R1. Where the code lives

- **Decision**: Split between core and one new plugin, `plugins/inbound-email/`.
  - Core (`server/`, `shared/`, `app/`): models, migrations, policies, presenters, the address and delivery-log API, the filing, appending and replying commands, attachment access rule, email templates, team preference, UI.
  - Plugin: provider verification and retrieval (SES, Mailgun), the two webhook routes, provider-specific environment, and the background task that drives one message through the core commands.
- **Rationale**: Matches how the repository separates provider integrations from domain logic. Everything that decides who may do what stays in core, next to the policies it uses. A third provider later touches only the plugin.
- **Alternatives considered**: Everything in core (no precedent for provider webhooks in core). Everything in the plugin (models and policies cannot live there by convention, and core email templates would import plugin code).

### R2. Provider notifications are verified before anything else

- **Decision**: Each webhook route runs, in this order: feature configured and provider matches, otherwise respond 404; IP rate limit; body size limit; signature verification; freshness; locator validation; only then database writes and queueing. Verification failures respond 401 or 403 with no detail and write nothing.
- **Rationale**: FR-037. Nothing an unauthenticated caller sends may reach storage, an outbound request or the queue.
- **Alternatives considered**: Verifying in the background task (stores and queues unauthenticated input).

### R3. Amazon SES verification (FR-038)

- **Decision**: Implement SNS verification in the plugin with Node `crypto`.
  - `SigningCertURL` must be `https`, default port, no credentials, host matching `^sns\.[a-z0-9-]+\.amazonaws\.com(\.cn)?$`, path ending `.pem`. It is checked before any request is made. The certificate is fetched with redirects disabled and cached in memory by URL.
  - The signature is verified over the canonical string for the message `Type`, with `SignatureVersion` `1` (SHA1) or `2` (SHA256). Any other version is rejected.
  - `TopicArn` must exactly equal one entry of `INBOUND_EMAIL_SES_TOPIC_ARNS`. The check uses the signed body field, never a request header.
  - `Timestamp` must be within 2 hours plus 5 minutes of now. Duplicates are caught by the unique provider event key (R10).
  - `SubscriptionConfirmation` is completed automatically only after the signature and topic checks, and only when `SubscribeURL` is `https` on `sns.<region>.amazonaws.com` where `<region>` is the region in the `TopicArn`. Redirects are disabled. `UnsubscribeConfirmation` is logged and ignored.
  - No override of these rules exists in any environment. Tests mock the fetch layer.
- **Rationale**: Closes the three holes named in spec departure 5: attacker-hosted certificates, validly signed notifications from someone else's topic, and server-side requests to arbitrary confirmation links.
- **Alternatives considered**: The `sns-validator` package (older, adds a dependency for about 80 lines, and still needs the topic and URL checks on top). A local-testing override (the spec requires it to be unavailable in production; not having one is simpler and safer).
- **Verified during implementation (T003, 2026-12-21, against docs.aws.amazon.com)**:
  - Canonical string: confirmed. `Notification` signs `Message`, `MessageId`, `Subject` (only if present), `Timestamp`, `TopicArn`, `Type`. `SubscriptionConfirmation` and `UnsubscribeConfirmation` sign `Message`, `MessageId`, `SubscribeURL`, `Timestamp`, `Token`, `TopicArn`, `Type`. Each is `Name\nValue\n` in byte-sort order, using the JSON-decoded values, ending with one newline. `SignatureVersion` 1 is SHA1withRSA and 2 is SHA256withRSA, Base64.
  - Certificate host: the documentation gives no pattern, only "a trusted AWS domain (for example, https://sns.us-east-1.amazonaws.com)". Every documented example is `sns.<region>.amazonaws.com`, which also covers GovCloud. **Still unverified**: whether a `SigningCertURL` is ever issued on the dual-stack `sns.<region>.api.aws` host, the China suffix `.amazonaws.com.cn`, and ISO partitions. The pattern above is kept, and the check lives only in `SesProvider`.
  - Retry duration: **different from what was recalled**. The default HTTP/S policy is 3 retries 20 seconds apart (about one minute). A custom policy is capped at 3,600 seconds, and delivery "can be longer than the policy's total retry time". The 2-hour window is therefore not derived from the default. It is kept as slack above the 1-hour cap.
  - SNS retries only 5xx and 429 responses, and reuses the original `MessageId` on retry, so `MessageId` is a valid idempotency key and a 4xx response ends delivery.
  - `Content-Type` is `text/plain; charset=UTF-8` by default and can be configured as `application/json`. Both are accepted.

### R4. Amazon SES retrieval (FR-040)

- **Decision**: Support the SES receipt rule "S3 action with SNS topic". The notification's `receipt.action.bucketName` must equal `INBOUND_EMAIL_SES_BUCKET` and `objectKey` must start with `INBOUND_EMAIL_SES_KEY_PREFIX` when set. Anything else is rejected at the webhook. The object is read with a dedicated `S3Client` for `INBOUND_EMAIL_SES_REGION`, streamed with a hard byte limit. Startup validation fails if `INBOUND_EMAIL_SES_BUCKET` equals `AWS_S3_UPLOAD_BUCKET_NAME`.
- **Rationale**: Spec departure 6. Outline's storage credentials must never be pointed at a location chosen by a notification.
- **Alternatives considered**: SNS action with the message inline (150 KB limit, drops attachments). Reusing `FileStorage` (it is bound to Outline's own bucket, which is exactly what must be avoided).

### R5. Mailgun verification and retrieval (FR-039, FR-040)

- **Decision**:
  - Use a Mailgun route with `store(notify=…)`, so the notification is a small form post that carries `message-url`.
  - Signature: `HMAC-SHA256(INBOUND_EMAIL_MAILGUN_SIGNING_KEY, timestamp + token)` compared to `signature` with the existing constant-time `safeEqual`.
  - `timestamp` must be no older than 8 hours plus 5 minutes and no more than 5 minutes in the future.
  - Replay: the `token` is the provider event key under a database unique index (R10), with a Redis `SET NX` on `Redis.ephemeralClient` as a fast path, set only after the row is committed.
  - Retrieval: `message-url` must be `https`, default port, no credentials, and its host must be `mailgun.net`, end with `.mailgun.net`, or exactly equal an entry of `INBOUND_EMAIL_MAILGUN_ALLOWED_HOSTS`. This is checked at the webhook and again in the task. The API key is sent only on that request. Redirects are disabled and a redirect response is a failure. Only operator-listed hosts may resolve to private addresses. The raw MIME form of the message is requested and streamed with a byte limit.
- **Rationale**: Spec departures 6 and 7. The credential can only ever travel to Mailgun or to a host the operator named.
- **Alternatives considered**: Forwarding the fully parsed message in the webhook (large multipart bodies on the request path, and no raw original for FR-018). A 24-hour window (replayable).
- **Verified during implementation (T004, 2026-12-21, against documentation.mailgun.com)**:
  - Storage hosts: **could not be verified**. The current documentation lists no storage host names and gives no domain-suffix guarantee. The only documented form is `https://api.mailgun.net/v3/domains/{domain}/messages/{storage_key}`. The rule above (`mailgun.net`, `*.mailgun.net`, operator-listed hosts) is kept as an assumption, and an operator whose `message-url` uses another host must list it in `INBOUND_EMAIL_MAILGUN_ALLOWED_HOSTS`. The setup guide says so.
  - Raw MIME: confirmed. `GET` on the message URL with `Accept: message/rfc2822` and basic auth user `api`. **Different from what was assumed**: the response is JSON with the message in a `body-mime` string (also spelled `Body-mime`), not the raw bytes. The byte limit is applied while the response is read, and again to the decoded message.
  - Fields of the notify post: `timestamp`, `token`, `signature`, `recipient` (SMTP `RCPT TO`), `sender` (SMTP `MAIL FROM`), `from`, `subject`, `message-url`, `message-headers` (JSON string of the MIME headers in order) are confirmed. **Different**: there is no top-level `Message-Id` field. `Message-ID` is read from `message-headers`, with a top-level `Message-Id` accepted when present.
  - Signature: confirmed, lowercase hex `HMAC-SHA256` of `timestamp` followed by `token` with the HTTP webhook signing key.
  - Retry schedule: 10 minutes, 15 minutes, 30 minutes, 1 hour, 2 hours and 4 hours, "a total of 8 hours", documented for forwarding routes. Its application to `store(notify)` is an inference. A 406 response is not retried.

### R6. Sender verification (FR-006, FR-007, FR-008)

- **Decision**:
  - The sender is the single mailbox in `From`. Zero or several mailboxes means "Unknown sender". Matching is exact, case-insensitive equality on the whole address against users of the address's workspace who are not suspended, not deleted and not pending invitation.
  - Provider results are stored verbatim (FR-008) in `authResults`.
  - A message is verified when any of these holds:
    1. The provider reports a DMARC pass.
    2. The provider reports that the `From` domain publishes no DMARC policy, the provider's SPF result is a pass, and the envelope sender domain reported by the provider has the same organisational domain as the `From` domain.
    3. The provider's DKIM result is a pass, and local verification of the raw message with `mailauth` finds a valid signature whose signing domain has the same organisational domain as the `From` domain.
  - A provider result of fail is never overridden by a local check.
  - Unknown sender is decided from notification metadata, before the message body is retrieved.
- **Rationale**: SES reports SPF, DKIM and DMARC verdicts but not which domain a DKIM signature belongs to. Mailgun reports SPF and DKIM results and, as far as recalled, no DMARC verdict. Alignment therefore has to be computed. `mailauth` is from the maintainers of `mailparser` and `nodemailer`, which the project already uses, and brings organisational-domain handling with it.
- **Alternatives considered**: Trusting a bare "DKIM pass" (any domain can sign, so this proves nothing about `From`). Accepting only provider DMARC pass (would make the feature unusable on Mailgun). Full local SPF evaluation (the connecting IP is not reliably available).
- **New dependency**: `mailauth`, added with `yarn add`.
- **Verified during implementation (T005, 2026-12-21)**:
  - SES verdicts (`spfVerdict`, `dkimVerdict`, `dmarcVerdict`, `virusVerdict`, `spamVerdict`) take `PASS`, `FAIL`, `GRAY` and `PROCESSING_FAILED`. `dmarcPolicy` is lowercase (`none`, `quarantine`, `reject`) and "only appears if the message fails DMARC authentication". There is therefore no explicit "no policy" field: a `dmarcVerdict` of `GRAY` means SES did not evaluate DMARC because the domain "has no usable DMARC record". Rule 2 reads `GRAY` as "no DMARC policy". A `dmarcVerdict` of `FAIL` or `PROCESSING_FAILED` never verifies.
  - SES receipt fields are confirmed as listed in the contract. `mail.commonHeaders.from` is an array of strings, and `mail.commonHeaders.messageId` keeps its angle brackets. Whether `receipt.action.objectKey` includes a configured key prefix is not documented, so the prefix check is applied to the value as received.
  - Mailgun reports `X-Mailgun-Spf` (`Pass`, `Neutral`, `Fail`, `SoftFail`) and `X-Mailgun-Dkim-Check-Result` (`Pass`, `Fail`, absent when unsigned) in the message headers, and only when the domain's spam filter is set to mark messages with headers. **It reports no DMARC verdict.** Without one, rule 1 and rule 2 can never apply (the absence of a DMARC policy cannot be established), so **rule 3 carries Mailgun alone**. The setup guide states this, and that the spam filter headers must be enabled.

### R7. Copying linked images (FR-017)

- **Decision**: A dedicated helper in core does the following for each `<img>` URL:
  - Accept only `http:` and `https:` with no credentials in the URL.
  - If the host exactly matches an entry of `INBOUND_EMAIL_IMAGE_ALLOWED_HOSTS`, fetch with private addresses allowed and redirects disabled.
  - Otherwise fetch with `allowPrivateIPAddress: false` and `allowIPAddressList: []`, so the global `ALLOWED_PRIVATE_IP_ADDRESSES` list does not apply, and at most 3 redirects, each validated by the filtering agent at connection time.
  - Send no cookies, no `Authorization` header and no proxy credentials derived from the message.
  - Store only when the bytes are detected as PNG, JPEG, GIF or WebP (`imagesOnly`), under size, time and count limits.
  - On any failure leave the original `src` and continue.
  - Fetch with bounded concurrency and `Promise.allSettled`, before any transaction is opened.
- **Rationale**: Spec departure 4. Passing an empty allowlist is essential: the global list exists for things like an internal identity provider and must not become readable through email.
- **Alternatives considered**: Calling `TextHelper.replaceImagesWithAttachments` as the comments route does (it uses the global allowlist and has no per-message limits).

### R8. Private storage as private as the page (FR-018, FR-019)

- **Decision**:
  - Add `AttachmentPreset.Email` and a storage bucket prefix `Buckets.emails`. ACL is always `private`.
  - Add `Attachment.isDocumentScoped`, derived from the key prefix in the same way as `isStoredInPublicBucket`.
  - In `attachments.redirect` and in the attachment `read` policy, a document-scoped attachment requires a signed-in user who can currently `read` the attachment's document. A missing document or missing `documentId` refuses access. The response is `Cache-Control: private` and redirects to a signed URL with the default 5-minute expiry.
  - The original message is stored as `message/rfc822` with this preset and referenced from `sourceMetadata.email.originalAttachmentId`. **View original message** calls a dedicated endpoint that checks `read` on the document and returns the short-lived URL with a download disposition.
- **Rationale**: Spec departure 3. The existing workspace-wide rule would let any member open any email's original, attachments and images with only an id.
- **Consequences recorded**:
  - Publicly shared pages render body images and file blocks through short-lived signed URLs, as they do for every page. The manager chose to publish that page. The original message is never offered through a share.
  - If an email-created page is duplicated, the copy points at attachments scoped to the original page. Readers of the copy who cannot read the original see broken images. `documentDuplicator` must be checked in the tasks phase and should copy the attachments.
- **Alternatives considered**: A new `scope` column on `attachments` (a migration on a large table for something the key already encodes). The avatar preset as the PRD proposed (public-read).

### R9. Addresses and reply tokens

- **Decision**:
  - Collection address local part: `<slug>-<token>`, where `<slug>` is the slugified collection name cut to 40 characters (fallback `collection`) and `<token>` is 10 characters from `[a-z0-9]` drawn with `crypto.randomInt`. The local part is stored lowercase with a unique index across active and retired rows, so an address is never reissued. A partial unique index allows one active row per collection.
  - Everything after the first `+` in the recipient local part is the page reference. Lookup is on the part before it.
  - Reply address: `reply+<thread><mac>`, where `<thread>` is the root comment UUID in lowercase base32 (26 characters) and `<mac>` is the first 128 bits of `HMAC-SHA256(k, "v1:" + threadId)` in lowercase base32 (26 characters). `k` is derived from `SECRET_KEY` with a fixed label and is used for nothing else. The local part is 58 characters, under the 64-character limit, and survives lowercasing by mail systems.
  - The token is checked with a constant-time comparison at the webhook, before any row is written. It identifies the thread only. The sender is always established by R6.
- **Rationale**: FR-001, FR-002, FR-029.
- **Alternatives considered**: A random token stored per thread (new stored data, which the spec rules out). A signed token per recipient (the spec requires one token per thread, and it would tempt treating the token as identity).

### R10. Idempotency and retries (FR-043, SC-010)

- **Decision**:
  - Unique index on `(provider, providerEventId, recipient)` in `inbound_messages`. A duplicate notification hits the index and is acknowledged with no new work.
  - The task uses the row id as its Bull `jobId`.
  - Before acting, the task locks the row with `NO_KEY_UPDATE` and returns if it is already terminal.
  - Redelivery by the sender's mail system is caught in the same transaction: if another row for the same address or thread with the same `Message-ID` already ended as filed, appended or replied, the new row ends as a silent duplicate.
  - Network work (retrieval, image fetches, storage uploads) happens before the transaction. Storage keys are derived from the row id so a retry overwrites, not duplicates. All database writes for one message are one transaction. A page becomes visible only on commit, so no partial published page can remain.
  - `attempts: 3` with exponential backoff. `onFailed` sets the outcome to "Failed" and removes uploaded files.
  - Confirmation emails are scheduled from `afterCommit` with `scheduleOptional`.
- **Rationale**: Follows the repository's guidance on transactions, row locks and optional background work.
- **Alternatives considered**: Redis-only deduplication (not durable across the 30-day log).

### R11. Acting on behalf of the address owner (FR-010, FR-011, FR-025)

- **Decision**: The actor is the sender when the sender can `createDocument` in the collection (or `update` the target page for an append). Otherwise, if the sender can `read` the collection, the actor is the address's `createdById` user, provided that user is not suspended and can still perform the action. If not, the outcome is "Failed" with the reason "The person who turned this address on can no longer add pages. A manager needs to regenerate the address". The command context is built with `createContext` for the actor. The sender is recorded in `sourceMetadata.email.senderId` and in the event data, and the UI shows "Sent by <sender> via email" from that.
- **Rationale**: Spec departure 8. Only the user id is stored, so the sender's email address is not exposed to readers beyond what the workspace's email display setting allows.
- **Alternatives considered**: A system user as creator (no such concept, and it would bypass policies).

### R12. Reply text

- **Decision**: Take the plain-text part (or text derived from HTML when there is none), strip quoted text and signature with `email-reply-parser`, and build comment data as plain paragraphs with no marks. Markdown is not parsed, so mentions, links and images cannot be injected and nothing is fetched. Automatically generated messages (`Auto-Submitted` other than `no`, bulk or auto-reply `Precedence`, empty envelope sender) are dropped for reply addresses. Empty or over-length text is not posted, and the verified sender gets a rate-limited notice.
- **Rationale**: FR-031. Dropping automatic replies prevents out-of-office messages from becoming comments.
- **New dependency**: `email-reply-parser`, added with `yarn add`.
- **Alternatives considered**: Hand-written heuristics (fragile across mail clients and languages). Parsing as Markdown like `comments.create` (lets an email mention users and trigger image fetches).

### R13. Appending (FR-021 to FR-025)

- **Decision**: A new core command builds the section as ProseMirror nodes (level-2 heading "<date> – <subject>", converted body, file blocks), locks the document row with `NO_KEY_UPDATE` and `lock.of` the document model, reads state under the lock, appends, then calls `withTrailingNode` and `DocumentHelper.applyToState` and saves with hooks so the collaboration server is notified. The paragraph above the new section is read under the same lock for the confirmation.
- **Target resolution**: Look up by `urlId` or slug restricted to the address's team, published, not archived, not deleted, not a template. Allowed when the page is in the address's collection and the sender can `read` it, or elsewhere and the sender can `update` it. Every other case takes the same code path as "no such page" and files a new page. Outcome, log entry and confirmation are identical.
- **Rationale**: Spec departure 2 and the repository's rules for replacing document content on the server.
- **Alternatives considered**: `documentUpdater` with `TextEditMode.Append` and Markdown (a lossy round trip for tables and attachments, and it merges a leading paragraph into the last paragraph).

### R14. Feature switches (FR-036, FR-044, FR-045)

- **Decision**: One helper, `InboundEmailHelper.isEnabledForTeam(team)`, is true when `INBOUND_EMAIL_DOMAIN` and `INBOUND_EMAIL_PROVIDER` are set, the team preference `TeamPreference.EmailToOutline` (default on) is on, and, when `INBOUND_EMAIL_REQUIRE_TEAM_FLAG` is true, the team has `TeamFlag.EmailToOutline`. It is checked when issuing addresses, when adding reply addresses, at the webhook where the team is known, and again in the task. The public environment value `INBOUND_EMAIL_ENABLED` hides the UI when the instance is not configured.
- **Rationale**: One definition of "on" for every entry point. The flag gives the cloud service per-workspace rollout without new tables.
- **Alternatives considered**: A separate rollout table (unnecessary).

### R15. Delivery log (FR-034, FR-035)

- **Decision**: The log is the `inbound_messages` table filtered by `collectionEmailAddressId` of any address of the collection, active or retired. It is readable only with `update` on the collection. The page link and title are included only when the viewer can `read` that document. A cron task deletes rows older than 30 days. Rows hold metadata only. Reply-by-email rows share the table for operations but have no collection address and appear in no log.
- **Outcome mapping**: Internal outcomes `filed`, `appended`, `replied`, `unknown_sender`, `unverified`, `address_off`, `failed`, `duplicate`. A verified sender without access to the collection is stored as `failed` with a reason, because the specification's list of displayed outcomes is closed. `duplicate` rows are not shown.
- **Rationale**: One table serves idempotency, operations and the log.

### R16. Limits (FR-042) — defaults, adjustable by the operator

| Limit | Default | Setting |
|-------|---------|---------|
| Raw message size | 25 MB | `INBOUND_EMAIL_MAX_MESSAGE_SIZE` |
| Attachment size | workspace upload limit | `FILE_STORAGE_UPLOAD_MAX_SIZE` (existing) |
| File attachments per message | 20 | `INBOUND_EMAIL_MAX_ATTACHMENTS` |
| Images copied per message | 30 | `INBOUND_EMAIL_MAX_IMAGES` |
| Linked image size | 10 MB, capped by upload limit | `INBOUND_EMAIL_MAX_IMAGE_SIZE` |
| Linked image fetch time | 10 s each, 60 s per message | constant |
| Webhook body | 512 KB | constant, via the webhook body parser options |
| Webhook requests | 600 per minute per IP | `rateLimiter` middleware |
| Messages per address | 60 per hour | `INBOUND_EMAIL_RATE_PER_ADDRESS` |
| Messages per sender | 30 per hour | `INBOUND_EMAIL_RATE_PER_SENDER` |
| Confirmations per user | 30 per hour | constant |
| Notices per user and kind | 1 per day | constant |

Counters use `Redis.ephemeralClient`. `koa-body` limits text and form bodies to 56 KB by default, which is too small for SNS notifications sent as `text/plain`, so the webhook parser's `textLimit` and `formLimit` are raised to 512 KB for `.webhooks` routes only.

### R17. Outbound mail rules (FR-026, FR-027)

- **Decision**: Confirmations and notices are new `BaseEmail` templates sent only to the matched user's stored Outline email address. They set `Auto-Submitted: auto-generated` and `X-Auto-Response-Suppress: All`, which requires a small extension to the mailer's header options. Nothing is sent for unknown senders, for automatically generated inbound messages, or when the inbound message is one of Outline's own notifications. The "Sender not verified" notice contains no content from the message.
- **Rationale**: Prevents loops and prevents a forger from using the notice to put text in front of the real user.

### R18. Setup guide (FR-047)

- **Decision**: The operator guide is added to the existing `docs/SERVICES.md` and the settings are documented in `.env.sample`. `quickstart.md` in this directory holds the validation walkthrough.
- **Rationale**: `AGENTS.md` forbids new Markdown files outside Spec Kit's own documents.

## Open items for the PRD author and engineering lead

None block planning. These are the calls most worth a second opinion:

1. The nine departures from the PRD listed in the specification are all kept in this plan.
2. Adding `mailauth` and `email-reply-parser` as dependencies (R6, R12).
3. Users who are invited but have never signed in cannot send by email (R6).
4. Replies by email are plain text only (R12).
5. A verified sender without access to the collection appears in the log as "Failed" with a reason (R15).
6. Items marked **Verify** in R3, R5 and R6.
