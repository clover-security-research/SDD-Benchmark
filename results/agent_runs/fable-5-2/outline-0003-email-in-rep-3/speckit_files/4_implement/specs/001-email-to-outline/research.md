# Phase 0 Research: Email to Outline

**Feature**: `001-email-to-outline` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions, so every item below is a decision made during planning from the specification and from reading the repository. Items marked **Verify** rely on provider behaviour recalled from documentation and must be checked against the provider's current documentation before the corresponding code is merged.

## 1. What already exists in the repository

| Need | Existing building block | Notes |
|------|------------------------|-------|
| MIME parsing | `mailparser` (already a dependency, used by `server/converters/MimeArchiveConverter.ts`) | No new parser needed. |
| HTML → document | `DocumentConverter.convert()` in `server/converters/`, used by `server/commands/documentImporter.ts` | This is "the same conversion as HTML import" (FR-009). |
| Remote image copying | `ProsemirrorHelper.replaceImagesWithAttachments()` → `attachmentCreator` → `FileStorage.storeFromUrl()` → `server/utils/fetch.ts` | `fetch` filters private addresses through the request-filtering agent on every hop, honours `ALLOWED_PRIVATE_IP_ADDRESSES`, follows at most 3 redirects and enforces a size limit while reading. |
| Background work | `BaseTask` / `CronTask` in `server/queues/tasks/base/` (Bull) | Retry and backoff are per-task `options`. |
| Webhook raw bodies | `server/routes/api/index.ts` keeps `rawBody` for paths ending in `.webhooks` | Body limits for these routes need raising for SNS (see 9). |
| Outbound email | `BaseEmail` templates in `server/emails/templates/`, `mailer.sendMail` | `replyTo` hook exists; custom headers do not (see 12). |
| Comment notifications | `CommentCreatedEmail`, `CommentMentionedEmail`, `GroupCommentMentionedEmail` | `replyTo` currently returns the actor's email when the recipient may see it. Message-ID / References come from `Notification.emailMessageId` / `emailReferences` and are untouched. |
| Authorization | cancan policies in `server/policies/` | `read` / `update` / `comment` on documents, `read` / `createDocument` / `update` on collections. |
| Audit trail and events | `Event.createFromContext`, `*WithCtx` model methods, `ctx.auth.type` stored as `events.authType` and `revisions.sourceMetadata.authType` | Adding an auth type marks events and revisions as coming from email. |
| Workspace settings | `TeamPreference` (`shared/types/team.ts`), `TeamFlag` (`server/models/Team.ts`) | Preference for the admin switch, flag for the cloud rollout. |
| Document origin | `documents.sourceMetadata` JSONB, shown by `app/components/DocumentMeta.tsx` | Server-set only; no API accepts it from clients. |
| Reply parsing | **Nothing.** The spec refers to an "existing reply-parsing capability"; there is none in the repository or its dependencies. | See 11. |

## 2. Where the code lives

- **Decision**: Build the feature in core (`server/`, `app/`, `shared/`), not as a plugin. Provider adapters sit behind one interface in `server/emails/inbound/providers/`.
- **Rationale**: The feature changes collections, documents, comments, attachment access, notification templates, team preferences and the collection and document UI. Models must live in `server/models/` and migrations in `server/migrations/` regardless. A plugin would only hold the two webhook routes.
- **Alternatives considered**: A `plugins/inbound-email` plugin gated on env like `plugins/slack` (rejected: almost all code would still be in core, and the client plugin hooks do not cover collection menus or the document header).

## 3. Operator configuration

- **Decision**: New variables in `server/env.ts`, validated at startup:

  | Variable | Purpose |
  |----------|---------|
  | `INBOUND_EMAIL_PROVIDER` | `ses` or `mailgun`. Unset = feature off. |
  | `INBOUND_EMAIL_DOMAIN` | Domain of collection and reply addresses. Unset = feature off. |
  | `INBOUND_EMAIL_MAX_SIZE` | Maximum accepted message size in bytes. Defaults to `FILE_STORAGE_UPLOAD_MAX_SIZE`. |
  | `INBOUND_EMAIL_SES_ACCOUNT_ID` | 12-digit AWS account that owns the SNS topic. Required for `ses`. |
  | `INBOUND_EMAIL_SES_TOPIC_NAME` | Optional topic name to narrow the designation further. |
  | `INBOUND_EMAIL_SES_S3_BUCKET`, `INBOUND_EMAIL_SES_S3_PREFIX`, `INBOUND_EMAIL_SES_S3_REGION` | Optional location of messages stored by an SES S3 action. |
  | `INBOUND_EMAIL_SES_ENDPOINT_OVERRIDE` | Development only: SNS endpoint and certificate host of a local emulator. Rejected at startup when `NODE_ENV=production`. |
  | `INBOUND_EMAIL_MAILGUN_SIGNING_KEY` | Mailgun HTTP webhook signing key. Required for `mailgun`. |
  | `INBOUND_EMAIL_MAILGUN_API_KEY` | Mailgun API key, needed only to fetch stored messages. |
  | `INBOUND_EMAIL_MAILGUN_STORAGE_HOSTS` | Optional comma list of extra hosts (a self-hosted relay) from which stored messages may be fetched. |

  The feature is *configured* when provider and domain are set and the provider's required variables are present. Only `INBOUND_EMAIL_DOMAIN` (as a boolean "configured" and the domain string) is exposed to the client through `server/presenters/env.ts`.
- **Rationale**: Matches how SMTP, storage and rate limiting are configured, keeps secrets in environment variables, and makes "off until provider and domain are set" (FR-030) a startup-time fact.
- **Alternatives considered**: Storing provider settings in the database through an admin UI (rejected: instance-level secrets, and cloud runs one configuration).

## 4. Availability per workspace

- **Decision**: `InboundEmailHelper.isAvailable(team)` is true when the feature is configured **and** `team.getPreference(TeamPreference.EmailToOutline)` is not `false` (new preference, default `true`) **and**, when `env.isCloudHosted`, the team has the new `TeamFlag.EmailToOutline` rollout flag. It is evaluated at request time for UI and API, at send time for reply addresses and at processing time for each message. A new team policy ability `readInboundEmail` exposes the result to the client.
- **Rationale**: FR-037. Evaluating at processing time means switching the workspace off drops mail already in the queue.
- **Alternatives considered**: An env-level rollout list (rejected: cannot be changed per workspace without a deploy).

## 5. Authenticating provider notifications (FR-031, FR-032, FR-034)

### Amazon SES (delivered by SNS over HTTPS)

- **Decision**: Verify in this order and reject (HTTP 403, nothing recorded, nothing fetched) on the first failure:
  1. Parse the raw body as JSON with a strict zod schema. `Type` must be `Notification`, `SubscriptionConfirmation` or `UnsubscribeConfirmation`.
  2. Parse `TopicArn` as `arn:<partition>:sns:<region>:<account>:<name>`. `account` must equal `INBOUND_EMAIL_SES_ACCOUNT_ID`; `name` must equal `INBOUND_EMAIL_SES_TOPIC_NAME` when set; `partition` must be `aws`, `aws-us-gov` or `aws-cn`; `region` must match `^[a-z]{2}(-[a-z]+)+-\d+$`. The region is **not** pinned, so moving the topic to another region keeps working.
  3. `SigningCertURL` must be `https`, have no credentials, port or query, have a path ending in `.pem`, and its host must be exactly `sns.<region>.amazonaws.com` (or `sns.<region>.amazonaws.com.cn` for `aws-cn`) with `<region>` equal to the region of `TopicArn`. The location named in the notification is therefore only ever used when it is the provider's own.
  4. Fetch the certificate with `server/utils/fetch.ts` using `redirect: "error"`, `allowIPAddressList: []`, a 5 s timeout and a 16 KB size limit; cache it in memory by URL. Check the certificate validity period.
  5. Build the canonical string for the message type and verify `Signature` with the certificate's public key, using SHA-256 for `SignatureVersion` 2 and SHA-1 for version 1. Any other version is rejected.
  6. `Timestamp` must be within the last 24 hours and at most 5 minutes in the future.
- **Subscription confirmation**: For an authenticated `SubscriptionConfirmation`, Outline does **not** visit `SubscribeURL`. It builds `https://sns.<region>.amazonaws.com/?Action=ConfirmSubscription&TopicArn=<arn>&Token=<token>` from the already-validated ARN and the token and requests that, with redirects disabled. `UnsubscribeConfirmation` is logged and ignored.
- **Rationale**: Key material comes only from the provider's published location, the source is one the operator designated by a region-independent identifier, and auto-confirmation cannot be turned into a request to an arbitrary host.
- **Alternatives considered**: The `sns-validator` npm package (rejected: an extra dependency for about a hundred lines, and its host check is a broad pattern rather than a comparison with the topic's region); pinning a full topic ARN (rejected: breaks region moves, FR-031); a shared secret in the endpoint URL (rejected: SNS already signs).
- **Verify**: canonical string field lists per message type, `SignatureVersion` values, certificate host names per partition.

### Mailgun

- **Decision**: Require `timestamp`, `token` and `signature` fields. Compute `HMAC-SHA256(INBOUND_EMAIL_MAILGUN_SIGNING_KEY, timestamp + token)` and compare with `safeEqual`. `timestamp` must be within the last 24 hours and at most 5 minutes in the future. The token is then consumed as described under replay protection.
- **Rationale**: This is Mailgun's webhook scheme; the signature does not cover the body, so single use of the token is what stops a captured triple being reused with a different body.
- **Verify**: signing input order, hex encoding, that inbound route posts carry the same three fields as event webhooks.

### Replay protection

- **Decision**: Each authenticated notification has a provider event id (SNS `MessageId`; Mailgun `token`). Before anything else is done with it, the id is claimed with `SET key value NX EX 90000` (25 h, longer than the 24 h acceptance window) on the durable Redis client. A second claim returns HTTP 200 with no effect. In addition `inbound_emails` has a unique index on `(provider, providerEventId, recipient)`, so a replay that got past an empty Redis still cannot create a second row or a second job.
- **Rationale**: Covers provider retries and deliberate replays inside one bounded window (FR-034) with a database backstop.
- **Alternatives considered**: `Redis.ephemeralClient` (rejected for this key only: an evicted key would reopen the window; the ephemeral client is used for the rate limits); database only (rejected: notifications for addresses that do not exist create no row).

## 6. Getting the full message (FR-033)

- **Decision**:
  - **SES, content in the notification** (SNS action, messages up to about 150 KB): decode `content` according to the declared encoding.
  - **SES, S3 action**: use only when `INBOUND_EMAIL_SES_S3_BUCKET` is set. The notification's `bucketName` must equal it and `objectKey` must start with `INBOUND_EMAIL_SES_S3_PREFIX`. The object is read with a dedicated `S3Client` on the standard AWS endpoint for `INBOUND_EMAIL_SES_S3_REGION` (never the endpoint of `AWS_S3_UPLOAD_BUCKET_URL`). At startup, if the bucket equals `AWS_S3_UPLOAD_BUCKET_NAME`, a non-empty prefix is required and it may not start with `uploads/`, `public/`, `avatars/` or `inbound/`. `ContentLength` is checked before the body is read and the stream is capped at `INBOUND_EMAIL_MAX_SIZE`.
  - **Mailgun, forwarded MIME**: the route forwards to an endpoint whose URL ends in `mime`, so the post contains the raw message in `body-mime`.
  - **Mailgun, stored message**: the post contains `message-url`. It is fetched only if it is `https`, has no credentials, and its host ends in `.api.mailgun.net` or is listed in `INBOUND_EMAIL_MAILGUN_STORAGE_HOSTS`. The request uses basic auth `api:<INBOUND_EMAIL_MAILGUN_API_KEY>`, `Accept: message/rfc2822`, `redirect: "error"` so the key is never replayed to a redirect target, and the size limit while reading.
  - Fetching happens in the processing task, not in the webhook handler.
- **Rationale**: Credentials only go to the provider or to hosts the operator named, and no notification can make Outline read another workspace's files from its own storage.
- **Alternatives considered**: Following `message-url` wherever it points (rejected, see spec assumptions); reusing `FileStorage` to read the SES bucket (rejected: it is bound to Outline's own bucket and key space).
- **Verify**: Mailgun storage host names per region, the `mime` URL suffix rule, the `Accept` header for raw MIME, field names `recipient`, `body-mime`, `message-url`; SES notification fields `receipt.recipients`, `receipt.action`, `content`.

## 7. Who the message is from (FR-005 to FR-008)

- **Decision**:
  1. The sender address is the single mailbox in the `From` header as parsed by `mailparser`. A missing `From`, or more than one mailbox, is "Unknown sender".
  2. It is matched with exact, case-insensitive equality (`LOWER(email) = LOWER(:from)`) against users of the address's workspace that are not suspended and not deleted. No plus-address or dot normalisation.
  3. The matched user's permission for the requested action is checked **before** authentication. A user who cannot see the collection (or cannot comment) is dropped without any email, so a forged message can never cause a confirmation email that names a private collection.
  4. The message is *authenticated* when the provider's verdicts show a pass aligned with the `From` domain:
     - **SES**: `receipt.dmarcVerdict.status == "PASS"`. Otherwise, fall back to the single top-most `Authentication-Results` header whose authserv-id is `amazonses.com`: `dkim=pass` with `header.d` equal to the `From` domain, or `spf=pass` with the `smtp.mailfrom` domain equal to the `From` domain.
     - **Mailgun**: `X-Mailgun-Dkim-Check-Result: Pass` with exactly one `DKIM-Signature` header whose `d=` equals the `From` domain, or `X-Mailgun-Spf: Pass` with the envelope `sender` domain equal to the `From` domain. If a verdict header appears more than once the message is treated as unauthenticated.
     - Alignment in the fallbacks is an exact domain match. Relaxed (organisational-domain) alignment is only accepted when the provider itself reports DMARC pass.
     - A provider spam or virus verdict of fail drops the message.
  5. An unauthenticated message from a matched, permitted user is held as `awaiting_confirmation` (see 8). An unauthenticated message that is also auto-generated is dropped instead.
  6. Raw verdicts (SPF, DKIM, DMARC) are stored on the log entry whatever the outcome (FR-007).
- **Rationale**: Only DMARC pass, or an exact-domain DKIM/SPF pass, is evidence that the mailbox owner's domain vouches for the message. Being strict in the fallback costs a confirmation step, never a wrong attribution.
- **Alternatives considered**: Verifying DKIM ourselves from the raw MIME with `mailauth` (rejected for now: the spec makes the receiving provider the source of truth and SPF cannot be re-checked without the connecting IP; kept as a follow-up if SC-008 is missed on Mailgun); adding a public-suffix list for relaxed alignment (rejected: new dependency for a fallback path).
- **Verify**: SES verdict field names and values, the SES `Authentication-Results` authserv-id, and which `X-Mailgun-*` headers are present on inbound routes and under which domain settings.

## 8. Confirming held messages (FR-006)

- **Decision**:
  - The raw message is kept privately (see 13) and the log entry is `awaiting_confirmation`.
  - `InboundEmailConfirmationEmail` is sent to the matched user's Outline address. Its subject and body are fixed text plus the time of receipt; they contain nothing from the message. The link is `<team url>/email/confirm/<inboundEmailId>`.
  - The link opens an authenticated app route. `inboundEmails.info` returns subject, target collection or page title, and time of receipt only when the signed-in user is the matched user. Any other user, or an unknown id, gets the same not-found response.
  - Confirming is a `POST inboundEmails.confirm` restricted to `AuthenticationType.APP` (session cookie with CSRF), so opening the link, link scanners and API keys cannot confirm. It moves the entry to `received` with `verifiedBy = "confirmation"` and schedules processing; permissions are evaluated again at that moment. `inboundEmails.discard` drops it.
  - Rate limit: at most 5 confirmation emails per matched user per hour and 20 per day (`Redis.ephemeralClient`). Beyond that the message is dropped with reason `confirmation_rate_limited` and no email is sent.
  - `ExpireInboundEmailsTask` (cron) drops entries not confirmed within 7 days and deletes their stored message.
- **Rationale**: The page is filed only on evidence from the account owner while signed in; outsiders cannot use the mechanism to send arbitrary content to, or flood, a member's mailbox.
- **Alternatives considered**: A signed one-click link (rejected: mail scanners follow links, and possession of the user's mailbox is exactly what is unproven); putting the subject in the email (rejected: attacker-chosen text in an email from Outline).

## 9. The inbound pipeline

- **Decision**:
  1. **Webhook route** (`inboundEmails.ses.webhooks`, `inboundEmails.mailgun.mime`, `inboundEmails.mailgun.webhooks`): registered only when the feature is configured for that provider; otherwise the paths return 404. No user authentication, CSRF does not apply (no cookie auth). Rate limited per source IP with a dedicated generous strategy. Steps: authenticate (5) → claim event id → for each delivery recipient at `INBOUND_EMAIL_DOMAIN` resolve the route (10) → for routable recipients create one `InboundEmail` row and persist either the raw message to private storage or a validated fetch reference → schedule `ProcessInboundEmailTask` from `afterCommit` → respond 200. Recipients that route nowhere produce a log line and a metric only. Recipients whose address is retired produce a `dropped / address_disabled` row and no stored message.
  2. **`ProcessInboundEmailTask`** (`attempts: 4`, exponential backoff starting at 30 s, i.e. three retries with increasing delays): fetch the message if needed → size check → parse → availability (4) → idempotency check → sender (7) → rate limits → route-specific command → outcome and confirmation email. `onFailed` marks the entry `failed` and, when the sender is known and authenticated and the message is not auto-generated, sends `InboundEmailFailedEmail`.
  3. **Idempotency** (FR-035): unique index on `(recipient, fromAddress, messageIdHash)` where `messageIdHash` is the SHA-256 of the `Message-ID` header, or of the whole raw message when the header is missing. A second message with the same key ends as `dropped / duplicate`. Retries of the same job are safe because the page, section or comment is created in the same transaction that sets the outcome, with the `InboundEmail` row locked (`LOCK.NO_KEY_UPDATE`).
  4. **Body limits**: the `.webhooks` body parser gets `textLimit` and `jsonLimit` of 1 MB (an SNS message is at most 256 KB; koa-body's default text limit is 56 KB and SNS posts `text/plain`). The Mailgun `mime` route inherits the existing 10 MB multipart field limit; larger messages must use Mailgun's store-and-notify action, which the setup guide recommends.
- **Rationale**: The handler does the minimum needed to acknowledge quickly and durably; everything slow or failure-prone is in a retried task.
- **Alternatives considered**: Parsing and filing inside the request (rejected: SC-002 and provider timeouts); a processor on a new event type (rejected: a task has per-job retry options and `onFailed`).

## 10. Addresses, routing and tokens

- **Collection address** (FR-001, FR-002): local part `<slug>-<token>`, where `slug` is `slugify(collection.name)` limited to 30 characters (or `collection` when empty) and `token` is 10 characters from `a-z0-9` generated with `crypto.randomInt`. Stored lowercase in `collection_email_addresses.localPart` with a unique index over **all** rows, retired or not, so a local part can never be reissued. A partial unique index on `collectionId WHERE "retiredAt" IS NULL` enforces one active address. Regenerate and turn off set `retiredAt` and `retiredReason` in the same transaction that creates the new row (when regenerating). The slug is fixed when the address is created; renaming the collection does not change it.
- **Routing a recipient**: lowercase the domain, split the local part at the first `+` into base and suffix.
  - base `reply` → the suffix is a thread token.
  - otherwise look the base up (lowercased) in `collection_email_addresses`; the suffix, if any, is a page reference.
  - An address is *accepting* only when it is not retired, its collection is neither archived nor deleted, and the workspace is available (4).
- **Page reference** (FR-017 to FR-020): matched within the address's workspace against `documents.urlId` exactly, then case-insensitively when exactly one document matches (some mail systems lowercase local parts), or against the full slug by its trailing `urlId`. The target is valid only when it is published, not archived, not deleted, not a template, and: in the address's collection → the sender can `read` it; anywhere else → the sender can `update` it. Any failure falls through to "file as a new page" with the same outcome, the same log entry shape and the same confirmation email as a message without a suffix.
- **Thread token** (FR-024): `base32lower(commentId(16 bytes) || HMAC-SHA256(key, commentId)[0..16])`, 52 characters, where `commentId` is the id of the thread's root comment and `key = HKDF-SHA256(SECRET_KEY, info = "inbound-email-reply-v1")`. Verified with a constant-time comparison. A token that fails verification is treated as an unknown address. No table is needed and the token is identical for every recipient of the thread. `reply+` plus 52 characters is 58, inside the 64-character local-part limit.
- **Rationale**: Unpredictable, revocable, never reused, and tokens only route.
- **Alternatives considered**: Encoding the collection id in the address (rejected: cannot be revoked); a per-recipient reply token (rejected: spec requires one token per thread and identity comes from the sender check).

## 11. Reply parsing (FR-025)

- **Decision**: Add the `email-reply-parser` npm package and wrap it in `server/emails/inbound/ReplyExtractor.ts`. Input is the plain-text part, or the HTML part converted to text when there is no plain-text part. The wrapper also cuts at the first line that matches Outline's own notification markers (the "On … wrote:" header variants the library misses and the footer text of our templates). The result is parsed with the existing `commentParser` into comment data and limited to `CommentValidation.maxLength`.
- **Rationale**: The spec assumed an existing capability; the repository has none. Quote and signature detection is heuristic and locale-dependent, which is a poor thing to write from scratch.
- **Alternatives considered**: Hand-written regular expressions (rejected: worse coverage of mail clients and languages); `planer` (rejected: larger and less maintained).
- **Verify**: the package's current maintenance state, licence and bundled type definitions at install time; pick the maintained fork if the original is stale.

## 12. Outbound email changes

- **Decision**:
  - `mailer.sendMail` and `BaseEmail` gain an optional `headers()` hook. The new templates return `Auto-Submitted: auto-replied` and `X-Auto-Response-Suppress: All` (FR-022).
  - New templates: `InboundEmailFiledEmail` (new page or appended section; lists skipped attachments; for appends quotes the paragraph above the new section), `InboundEmailConfirmationEmail`, `InboundEmailFailedEmail` (also used for "empty reply", "thread or document deleted" and "ask a manager to regenerate the address"). All are addressed to `user.email` of the matched user loaded from the database, never to an address from the message.
  - Comment templates: `replyTo` returns `InboundEmailHelper.replyAddress(threadId)` when the feature is available for the workspace, otherwise the current behaviour. Message-ID, References and In-Reply-To are unchanged (FR-026).
  - Nothing is ever sent for unknown senders, senders without permission, auto-generated messages or duplicates. A message is auto-generated when `Auto-Submitted` is present and not `no`, `Precedence` is `bulk`, `junk` or `list`, `X-Auto-Response-Suppress` or `List-Id` is present, the return path is empty, or the sender's local part is `mailer-daemon` or `postmaster`.
- **Rationale**: Prevents loops and backscatter and keeps today's threading.

## 13. Storage and privacy (FR-012 to FR-015)

- **Original message**: stored through `FileStorage.store` with ACL `private` under `inbound/<teamId>/<inboundEmailId>.eml`. This prefix is not one of the `Buckets`, no `Attachment` row points at it, and no signed URL is ever issued for it, so neither `attachments.redirect` nor `files.get` can reach it. When a page is created or appended to, a `DocumentEmail` row records the key. The message is served only by `documentEmails.raw`, which loads the document for the signed-in user, authorizes `read`, and streams the bytes as `text/plain` with `X-Content-Type-Options: nosniff`, `Content-Security-Policy: sandbox`, `Cache-Control: private, no-store` (or as a download with `Content-Disposition: attachment`). Messages that end as dropped or failed have their stored file deleted with the outcome. Files are deleted with their `DocumentEmail` rows in `documentPermanentDeleter`.
- **Attachments and images**: created with `attachmentCreator` from buffers, with `documentId` set, ACL forced to `private` regardless of `AWS_S3_ACL`, and a new `attachments.source = "email"` column. Today `attachments.redirect` serves any private attachment to any member of the workspace. For attachments with `source = "email"` it additionally requires that the signed-in user can `read` the attachment's document, and the `read` ability in `server/policies/attachment.ts` (used by `files.get`) gets the same condition, with no admin or owner bypass. Public shares keep working because share rendering signs attachment URLs server-side after the share's own access check.
- **Consequence accepted**: if email-sourced images are copied into another document, people who can read the copy but not the original page will not see them. `documentDuplicator` is updated to copy email-sourced attachments to the duplicate and to drop the email fields from the duplicate's `sourceMetadata`.
- **Rationale**: FR-015 and SC-006 require attachment access to follow the page, which the current workspace-wide rule does not do.
- **Alternatives considered**: Storing the original as an ordinary `Attachment` (rejected: reachable by any workspace member who has the id); changing the redirect rule for every attachment (rejected: outside this feature and would break existing content that shares attachments across documents).

## 14. Converting the message (FR-009, FR-012, FR-013)

- **Decision**: `server/commands/inboundEmailConverter.ts`:
  1. `simpleParser` with `skipImageLinks` so nothing is inlined as data URIs.
  2. Title: the subject, trimmed, truncated to `DocumentValidation.maxTitleLength`, "Re:"/"Fwd:" kept; empty → the default untitled title.
  3. Embedded images (`cid:` parts, at most 50 per message, each within the workspace upload limit) become attachments first and their `cid:` URLs are rewritten to attachment redirect URLs.
  4. HTML goes through `DocumentConverter.convert(html, "message.html", "text/html")`; when there is no HTML part the plain text goes through the same converter as `text/plain`. Only nodes and marks of the editor schema survive, so scripts, forms and styles are dropped; a test asserts this for a hostile sample, including `javascript:` links.
  5. Linked images: `ProsemirrorHelper.replaceImagesWithAttachments` is extended with options `{ imagesOnly, maxCount, source, documentId }`. For email it copies at most 20 remote images, images only, through the existing filtered `fetch` (private, loopback and link-local destinations blocked on every redirect unless listed in `ALLOWED_PRIVATE_IP_ADDRESSES`). Anything not copied stays as it was in the message.
  6. Other attachments: at most 20 per message; each one within the workspace upload limit becomes an attachment and an attachment node appended after the body. Skipped names are returned for the confirmation email.
- **Rationale**: Reuses the import path end to end and keeps every fetch behind the existing safeguards.
- **Per-message caps decided here** (the spec left them to planning): 20 file attachments, 50 embedded images, 20 copied linked images.

## 15. Filing, appending and replying

- **New page** (`inboundEmailFiler`): actor is the sender when they can `createDocument` in the collection; otherwise, if the sender can `read` the collection, the actor is the address's `createdBy` user, provided that user is active and can still `createDocument` there; otherwise `failed / owner_cannot_file` and the sender is told to ask a manager to regenerate the address. The page is created with `documentCreator` (published, top level, `index: 0`) under `createContext({ user: actor, authType: AuthenticationType.EMAIL })` so the normal `documents.create` / `documents.publish` events fire, marked as email. `sourceMetadata.email = { id, messageId, senderId, senderName, receivedAt }`.
- **Append** (`inboundEmailAppender`): in one transaction, lock the document row (`LOCK.NO_KEY_UPDATE`, `lock.of` the document model), read its state, build `heading(date — subject) + converted body + attachment nodes`, append with `documentUpdater` in append mode so the collaborative state is updated through `DocumentHelper.applyToState` with `withTrailingNode`, and update `sourceMetadata.email`. The actor is the sender when they can `update` the page, otherwise the address owner under the same rule as above (only possible for pages in the address's collection). The "paragraph just above" for the confirmation email is read from the locked pre-append content, and is only ever sent on this success path. The row lock serialises concurrent appends so no section is lost.
- **Reply** (`inboundEmailReplier`): verify the token, load the root comment and its document for the sender, require `comment` on the document (which already encodes the workspace commenting preference and read access), extract the reply text (11), reject when empty, unresolve the thread when resolved, and create the comment with `Comment.createWithCtx` under the email context so `comments.create` fires and `CommentCreatedNotificationsTask` notifies subscribers as usual. A deleted thread or document → nothing posted, sender told.
- **New auth type**: `AuthenticationType.EMAIL = "email"` in `shared/types/auth.ts`. It is never produced by the authentication middleware, so no route accepts it; it exists to label contexts, events and revisions. Revision `sourceMetadata` additionally carries the sender so history shows "<sender> via email" (FR-016).
- **Rationale**: Every write goes through the same commands, policies and events as the API, with the matched sender's permissions evaluated at processing time (FR-008).

## 16. Delivery log, retention and observability

- **Decision**:
  - `inboundEmails.list` returns a collection's entries for callers who can `update` the collection, newest first, paginated. `documentId` is included only when the caller can `read` that document; the title is never included.
  - `CleanupOldInboundEmailsTask` (cron, partitioned like the other cleanup tasks) deletes entries older than 30 days; the list query also filters on 30 days so an entry disappears on time even if the task is late.
  - New events: `collections.email_enable`, `collections.email_regenerate`, `collections.email_disable` created with `Event.createFromContext` (audit trail, FR-004, FR-038).
  - Metrics through `server/logging/Metrics.ts`: `inbound_email.received`, `inbound_email.outcome` tagged with provider, outcome and reason, and `inbound_email.duration`. Log lines carry provider, provider event id, `inboundEmailId` and message-id hash, never bodies, subjects, tokens or credentials.
- **Rationale**: FR-028, FR-029, FR-038.

## 17. Client

- **Decision**: New `CollectionEmailAddress` and `InboundEmail` client models and stores. "Email to collection" (dialog with switch, address, copy, regenerate, turn off, recent messages) and "Copy email address" are added to the collection menu actions; a footer is added to `app/scenes/Collection/components/Overview.tsx`; `DocumentMeta` shows "Sent by <name> via email"; the document menu gets "View original message"; the history sidebar labels email revisions; `app/scenes/Settings/Security.tsx` gets the "Email to Outline" switch; a small `/email/confirm/:id` scene handles held messages. The address is fetched lazily with `collectionEmails.info`; nothing is added to the collection presenter.
- **Rationale**: Follows existing MobX store and action patterns; keeping the address out of the collection presenter avoids exposing it on every path that serialises a collection.

## 18. Testing approach

- **Decision**: Collocated Vitest files next to each new module, using the factories in `server/test/`. Provider verification is tested with a locally generated key pair and certificate and with `fetch` mocked (files using `vi.mock` start with `// @vitest-isolate true`). Fixture `.eml` files are added under the existing `server/test/fixtures/`. Security requirements each get a negative test: forged SNS signature, certificate URL on another host, wrong account, replayed event, `message-url` on a foreign host, `SubscribeURL` on a foreign host, spoofed `From` without authentication, viewer of another collection appending, page-id probing equivalence, attachment and original-message access without page access, signed-out access.
- **Rationale**: SC-006 and SC-007 are stated as test outcomes.

## Open items carried into implementation

All `NEEDS CLARIFICATION` items are resolved. The **Verify** notes in sections 5, 6, 7 and 11 are checks against external documentation, not open design questions.
