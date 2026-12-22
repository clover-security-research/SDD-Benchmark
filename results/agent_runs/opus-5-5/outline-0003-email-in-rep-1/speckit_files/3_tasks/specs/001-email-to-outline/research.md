# Research: Email to Outline

**Feature**: `001-email-to-outline` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

This document resolves the open technical questions in the plan's Technical Context. Each entry records the decision, why it was made, and what else was considered. Every decision was made without a stakeholder review (nobody was available), so each one is based on the existing codebase and the spec. Decisions that depart from the PRD follow the spec's Assumptions section.

---

## R1. Where the feature lives

- **Decision**: Split the work three ways:
  1. A new server plugin `plugins/inbound-email/` holds provider intake (SES, Mailgun), webhook routes, the processing tasks, the cleanup cron task, the address and delivery-log API routes, and the confirmation email template. It registers only when `INBOUND_EMAIL_PROVIDER` and `INBOUND_EMAIL_DOMAIN` are set, in the same way as `plugins/slack/server/index.ts`.
  2. Core code holds the models and migrations (`server/models/`, `server/migrations/`), policies (`server/policies/`), the reply-address change on comment notifications (`server/emails/templates/Comment*Email.tsx`), the shared types (`shared/types/`), and a new `commentCreator` command.
  3. The client UI goes in `app/`: the collection menu, the Overview footer, the dialog, `DocumentMeta`, and the workspace preference.
- **Rationale**: Models in this repository always live in `server/models` (`WebhookDelivery` serves the webhooks plugin the same way). Plugin registration keeps the webhook endpoints and tasks off instances that have no provider. The `plugins/email` directory already exists for magic-link sign-in, so a separate name avoids confusion.
- **Alternatives considered**: Putting everything in core was rejected because endpoints would be exposed on instances that never configure a provider. Extending `plugins/email` was rejected because that plugin is about authentication and mixing the two would blur ownership.

## R2. Provider intake: SES

- **Decision**: Use an SES receipt rule with an **SNS action** for messages up to 150 KB, which carries the content inline. Larger messages use an **S3 action plus an SNS topic notification**. Outline exposes `POST /api/inboundEmail.ses.webhooks`. For each request it:
  1. Parses the SNS envelope from the raw body. SNS sends `text/plain`.
  2. Validates `SigningCertURL`. It must be `https:`, have no port, userinfo or query string, and have a host matching `^sns\.[a-z0-9-]+\.amazonaws\.com(\.cn)?$`. That pattern covers the commercial, GovCloud and China partitions. The one exception is the optional `INBOUND_EMAIL_SES_TEST_SNS_HOST`, which may use `http:` for LocalStack.
  3. Fetches the PEM through `server/utils/fetch` with `redirect: "error"`, a 5 s timeout and a 16 KB size cap. The certificate is cached in memory for 24 h by URL and must be a valid X.509 certificate.
  4. Verifies the signature with `node:crypto`. `SignatureVersion` 1 uses SHA1withRSA and 2 uses SHA256withRSA. The string to sign is built with the SNS field order for `Notification` and for `SubscriptionConfirmation`.
  5. Parses `TopicArn` (`arn:<partition>:sns:<region>:<account>:<name>`) and requires `<account>` to be in `INBOUND_EMAIL_SES_AWS_ACCOUNT_IDS`. Region is not checked, so topics can move between regions during DR drills.
  6. For a `SubscriptionConfirmation`, it follows `SubscribeURL` only if the URL passes the same host check as step 2. It never uses a URL found anywhere else.
  7. For a `Notification`, it schedules `ProcessInboundEmailTask` and returns `200`.
- **Large messages (FR-024)**: The task reads `receipt.action.objectKey` but **ignores** `receipt.action.bucketName` except to check that it equals `INBOUND_EMAIL_SES_BUCKET`. It reads only from `INBOUND_EMAIL_SES_BUCKET` with a dedicated `S3Client`. Startup validation refuses a configuration where that bucket equals `AWS_S3_UPLOAD_BUCKET_NAME`. Before downloading, it checks `ContentLength` against `INBOUND_EMAIL_MAX_MESSAGE_SIZE` and enforces the same limit while streaming.
- **Rationale**: SNS signature verification is the only authentication SES offers for HTTP delivery. Restricting the certificate host, subscription host, topic owner and bucket closes the four forgery paths named in the spec (SC-007). Account-level trust satisfies the DR requirement. No new dependency is needed because `node:crypto` handles X.509 and RSA verification, and `@aws-sdk/client-s3` is already installed.
- **Alternatives considered**:
  - The `sns-validator` / `aws-sns-message-validator` packages were rejected. They are small and unmaintained, and they don't support the operator test host or account-id trust.
  - Pinning a single `TopicArn` was rejected because it breaks region moves.
  - Polling S3 or SQS was rejected because it adds latency and infrastructure for self-hosters.

## R3. Provider intake: Mailgun

- **Decision**: Use a Mailgun route with `store(notify="https://<outline>/api/inboundEmail.mailgun.webhooks")`. For each request the endpoint:
  1. Requires `timestamp`, `token`, `signature` and `message-url`.
  2. Checks `HMAC-SHA256(INBOUND_EMAIL_MAILGUN_SIGNING_KEY, timestamp + token)` with `safeEqual`.
  3. Requires `|now − timestamp| < 24 h`.
  4. Records the token with `SET inbound:mg:tok:<sha256(token)> 1 NX EX 86400` on `Redis.ephemeralClient`. A second use of the same token is rejected (FR-025).
  5. Validates `message-url`. The host must be an official Mailgun host matching `^([a-z0-9-]+\.)*api(\.eu)?\.mailgun\.net$` over `https:`, or be listed in `INBOUND_EMAIL_MAILGUN_STORAGE_HOSTS`.
  6. Schedules the task.

  The task fetches the stored message as `Accept: message/rfc2822`, which returns JSON with `body-mime`. It sends `Authorization: Basic api:<key>` **only** when the host is an official Mailgun host. Operator-listed hosts are fetched without credentials. These relays are often internal (for example MinIO), so they are fetched with `allowPrivateIPAddress: true`, which is scoped to those listed hosts only. All stored-message fetches use `redirect: "error"`, so a redirect cannot move the API key or the request to another host. They also enforce the size limit while streaming.
- **What is trusted**: Mailgun's signature covers only `timestamp + token`, not the form body. The single-use token, together with TLS between Mailgun and Outline, keeps the body trustworthy. Recipients and mail-check results are therefore read from the fetched stored message (`recipients`, `X-Mailgun-Spf`, `X-Mailgun-Dkim-Check-Result`, `body-mime`) rather than from the notification form, wherever the stored copy has them.
- **Rationale**: Store-and-notify keeps the webhook request small, so the endpoint acknowledges quickly (FR-026). It also gives a retrievable copy for retries. The host and credential rules implement FR-025 and the Mailgun-trust deviation in the spec.
- **Alternatives considered**: `forward()` to a `.../mime` endpoint posts the full MIME inline, up to 25 MB, through the API body parser. That makes acknowledgement slow and memory-heavy, so it was rejected.

## R4. Request body parsing for webhook endpoints

- **Decision**: Use the existing `.webhooks` path convention in `server/routes/api/index.ts`, which keeps `rawBody` so signatures can be checked. Extend the webhook body-parser options with `textLimit: "512kb"` and `formLimit: "512kb"`. SNS posts `text/plain` with messages up to 256 KB, and koa-body's default `textLimit` is 56 KB. Route names are `inboundEmail.ses.webhooks` and `inboundEmail.mailgun.webhooks`. Both are unauthenticated and not covered by CSRF, because they have no cookie transport. Both are wrapped in `rateLimiter(RateLimiterStrategy.OneThousandPerHour)` per IP so that invalid requests only produce rate-limited logging.
- **Rationale**: This reuses the raw-body handling that already serves GitHub, GitLab and Granola webhooks. Without the limit change, inline SES content above 56 KB would be rejected with 413.
- **Alternatives considered**: A separate Koa app outside `/api` would duplicate middleware, so it was rejected.

## R5. Mail checks and the "verified" sender (FR-021)

- **Decision**: Normalize provider results into `MailAuthResults { spf, dkim, dmarc: "pass" | "fail" | "softfail" | "neutral" | "none" | "temperror" | "permerror" | "unknown", dkimDomains: string[] }`. A sender is **verified** when either of these holds:
  - `dmarc === "pass"`. SES supplies `receipt.dmarcVerdict`. For Mailgun, an `Authentication-Results` header added by Mailgun's own `authserv-id` is used when present.
  - `dkim === "pass"` and **every** `DKIM-Signature` `d=` tag in the message aligns with the `From` domain under relaxed alignment. The repository has no public-suffix library, so alignment is approximated without one: two domains align when they are equal or one is a dot-suffix of the other (`a.example.com` and `example.com`). This is no looser than real relaxed alignment for any signer that can actually produce a passing signature, because nobody can DKIM-sign as a public suffix such as `co.uk`. It is never looser for unrelated domains. No new dependency is needed.

  Requiring every signature to align is deliberately conservative. Provider DKIM verdicts are message-level, and an attacker could otherwise add their own valid signature next to a forged `From`. If this check fails the sender is only "unverified", which changes attribution (FR-014) and never blocks filing for collection addresses.
- **Rationale**: DMARC pass implies alignment. Neither provider reports which signature passed, so requiring every signature to align is the safe reading of "a DKIM signature that passes and aligns".
- **Alternatives considered**: Trusting `dkimVerdict` alone was rejected because it has no alignment and can be spoofed. Running our own DKIM verification (for example with `mailauth`) was rejected because it adds a dependency and DNS lookups on the hot path. It can be revisited if the false-unverified rate is too high.

## R6. Address format, lookup and regeneration

- **Decision**: The local part is `<slug>-<token>`.
  - `slug` is the collection name, lowercased and transliterated with the existing `slugify` helper (`server/utils/slugify`, already used by `Collection`). It is reduced to `[a-z0-9-]`, has repeated hyphens collapsed, is truncated to 40 characters and falls back to `collection`.
  - `token` is 10 characters from `[a-z0-9]`, drawn with `crypto.randomInt`. That gives 36¹⁰ ≈ 3.6 × 10¹⁵ values.

  Lookup goes by **token only**: the last 10 characters of the local part before any `+`, which must be preceded by `-`. The slug is decorative and may go stale after a rename. A unique index on `token` covers all retired and active rows, so a retired token can never be reissued. Regenerating runs in one transaction. It sets `retiredAt` on the active row, creates a new row with `ownerId = actor`, and writes an event. A partial unique index `WHERE "retiredAt" IS NULL` on `collectionId` enforces at most one active address per collection (FR-002). The address is reserved for non-personal collections.
- **Rationale**: Token-only lookup survives renames and makes guessing infeasible. Keeping retired rows lets the log show "Address turned off" for old addresses (Story 2, scenario 4).
- **Alternatives considered**:
  - Storing the full local part and matching it exactly was rejected because a rename would break existing addresses.
  - UUID tokens were rejected because the spec fixes 10 characters.
  - Personal collections were left out because only one person could ever use the address, and that adds UI paths for little value. This can be revisited.

## R7. Reply address and thread token (FR-018, FR-019)

- **Decision**: The reply address is `reply+<token>@<INBOUND_EMAIL_DOMAIN>`, where `token = base32lower(threadUuidBytes) ‖ base32lower(HMAC-SHA256(K, "comment-thread:v1:" ‖ threadId)[0..15])`. That is 26 + 26 = 52 characters, so the local part is 58 characters, within the RFC 5321 limit of 64. `K = HKDF-SHA256(SECRET_KEY, salt="", info="outline-inbound-email-reply-v1", 32)`. Parsing decodes the UUID and recomputes the MAC, comparing with `crypto.timingSafeEqual`. The token is not stored. It is the same for every recipient of a thread because it depends only on the thread id. `CommentCreatedEmail` and `CommentMentionedEmail` set `replyTo` to this address when `InboundEmailHelper.isEnabledForTeam(team)` is true. Otherwise they keep today's behavior (the actor's email when visible). `messageId` and `references` are unchanged.
- **Rationale**: The token can be derived and verified without a table and cannot be forged without `SECRET_KEY`. Base32 lowercase survives case-folding mail systems.
- **Alternatives considered**: A random token stored per thread would need a table and a lookup. A JWT is too long for a local part. A per-recipient token is ruled out by the spec, which also requires the forwarded-colleague case to work.

## R8. Sender matching and authorization

- **Decision**: Parse `From` with mailparser and use exactly one address. If there are several `From` addresses, the message is treated as unknown sender. The user is found with `User.findOne({ where: { teamId, [Op.and]: [where(fn("lower", col("email")), from.toLowerCase())], suspendedAt: null } })`, which excludes soft-deleted users through paranoid mode. That is exact case-insensitive equality, as AGENTS.md requires for linking by email. Authorization uses the existing cancan policies at processing time:
  - `read` on the address's collection for FR-012.
  - `createDocument` on the collection for FR-013 and FR-014.
  - `read` / `update` on the target document for FR-016.
  - `read` + `comment` on the document for FR-020. The `comment` policy already covers the team `Commenting` preference and the collection `commenting` flag.

  When the sender cannot read the collection, the log records `unknown_sender` (spec Assumption).
- **Rationale**: This reuses the policy layer. The same checks as in-app actions are what make SC-007 hold.
- **Alternatives considered**: Matching on secondary or linked emails was rejected because `User.email` is the account address of record.

## R9. Message conversion

- **Decision**: Add `server/converters/EmailConverter.ts`, which builds on `simpleParser(raw, { keepCidLinks: true })`.
  - **Body**: Use the HTML part when present. Otherwise use `textAsHtml`, which keeps paragraphs. Convert with `DocumentConverter.htmlToProsemirror`, the same path as the HTML import (FR-005). That path already strips `script/style/head/meta/link` and preprocesses tables and lists.
  - **Inline (`cid:`) images**: Upload each referenced part directly as an `Attachment` with `documentId` set, then rewrite the `cid:` reference to `attachment.redirectUrl`. They are not turned into data URIs.
  - **Linked images**: Copy them with the existing `attachmentCreator({ url })` → `FileStorage.storeFromUrl` path, which uses `server/utils/fetch`. That fetch blocks private, loopback, link-local and metadata addresses unless they are in `ALLOWED_PRIVATE_IP_ADDRESSES`, follows at most 3 redirects, re-validates each hop, and enforces a timeout and size limit (FR-008). At most `INBOUND_EMAIL_MAX_LINKED_IMAGES` are fetched per message. A failed fetch keeps the original link.
  - **File attachments** (non-inline parts): Create an `Attachment` per part up to `FILE_STORAGE_UPLOAD_MAX_SIZE`, up to `INBOUND_EMAIL_MAX_ATTACHMENTS` per message, and append an `attachment` node for each. Skipped parts are listed in a trailing paragraph and in the confirmation (FR-006).

  Attachment ids are derived deterministically as `uuidv5(inboundMessageId + ":" + partIndex)`. `attachmentCreator` already treats a supplied `id` as idempotent, so task retries don't duplicate uploads. `attachmentCreator` gains an optional `documentId` so email attachments are bound to their page (FR-010).
- **Rationale**: This gives the same fidelity and network protections as the existing importers without duplicating their logic. Uploading cid parts directly avoids base64 inflation and the MIME-archive inline caps that exist for a different use case.
- **Alternatives considered**: Running the message through `documentImporter` as `.eml` was rejected. It inlines parts as data URIs and only keeps the body, losing attachments and the original-message link. Converting to Markdown and appending through `TextEditMode.Append` was rejected because it loses fidelity on tables, attachments and images.

## R10. Appending to a page (FR-016, FR-017)

- **Decision**: Resolve `+<page>` with the shared `parseDocumentSlug`, which accepts a 10-character `urlId` or a full slug. Load it with `Document.findByPk(id, { userId })`. Only published, non-archived, non-deleted documents are eligible, and templates never are. Apply FR-016:
  - **(a)** Same collection and the sender can read it. Act as the sender if verified and `can(sender, "update", doc)`. Otherwise act as the owner, who must be active and pass `update`.
  - **(b)** Another collection: the sender must be verified and pass `update`.

  Anything else falls back to a new page, and the log `reason` carries nothing about the target. The append itself uses a new `DocumentHelper.appendNodesToDocument(document, nodes, actorId)`. It mirrors the `TextEditMode.Append` branch of `applyMarkdownToDocument`, never merging paragraphs, and then applies `assignMentionActors`, `assignMissingIds`, `withTrailingNode` and `DocumentHelper.applyToState`. A new `documentAppender` command calls it. The command takes the row lock with `LOCK.NO_KEY_UPDATE`, checks `stateGeneration` as `documentUpdater` does, and saves through the normal `document.updateWithCtx` path. History, revisions, websockets and collaboration then behave as for in-app edits (FR-029, AGENTS.md "Real-time Collaboration"). The section is a `heading` (level 2) with `<yyyy-mm-dd> — <subject>`, or only the date when the subject is empty, then an attribution paragraph, then the body, attachments and any skipped-file note.
- **Rationale**: Working at the node level preserves fidelity and guarantees that nothing above the section changes (FR-017). Taking the lock and checking the state generation serializes the append with live editors.
- **Alternatives considered**: Going through the collaboration server (Hocuspocus direct connection) is heavier and has no precedent for server-originated appends. The existing `stateGeneration` handling is already used by API updates.

## R11. Original message storage and "View original message" (FR-009, FR-010)

- **Decision**: Store the raw MIME at `FileStorage` key `uploads/<teamId>/email/<emailSourceId>/original.eml` with ACL `private`, regardless of `AWS_S3_ACL`. Do **not** create an `Attachment` row. A new `DocumentEmailSource` row (see data-model.md) records it. `GET/POST /api/documentEmailSources.original?id=` requires authentication, loads the source and its document, runs `authorize(user, "read", document)`, and redirects to `FileStorage.getSignedUrl(key, 60)` with `Cache-Control: no-store`. `documentPermanentDeleter` and `teamPermanentDeleter` delete the stored objects and rows.
- **Rationale**: `attachments.redirect` lets **any workspace member** open private attachments by id, which is an intentional design documented in `server/routes/api/attachments/attachments.ts`. An `Attachment` row would make the original as private as the workspace, not as the page. A dedicated endpoint with a document `read` check and a short-lived signed URL meets FR-009.
- **Images and attachments from email**: These are ordinary `Attachment` rows with `documentId` set and the private ACL. They match in-app uploads on the same page exactly, which is how this plan reads FR-010 ("same access as the page's other attachments"). Making all attachment access page-scoped would change behavior across the product and is out of scope.
- **Alternatives considered**: The profile-picture (`Avatar`) preset is public-read, which the spec rejects. Adding a flag to `Attachment` and special-casing `attachments.redirect` was rejected because it spreads email-specific logic into a hot generic route.

## R12. Idempotency, concurrency and retries (FR-027)

- **Decision**:
  - **Dedupe key**: `sha256(lower(recipient) + "\n" + (Message-ID header || provider message id))`. A unique index on `inbound_messages (recipient, dedupeKey)` backs it. The task inserts with `ON CONFLICT DO NOTHING` and then loads the row.
  - **Concurrency**: A `MutexLock` on `inbound-email:<inboundMessageId>` serializes duplicate deliveries (SES retry, To plus Cc, Mailgun retry). The lock is used because the routine makes network calls (uploads, image fetches) and should not hold a database connection meanwhile. Inside the lock, a row in a terminal status (`filed`, `appended`, `replied`, `dropped`, `failed`) means skip.
  - **Commit**: The document, comment or append is created in one transaction that also sets the terminal status using `UPDATE … WHERE status = 'received'`, after a `LOCK.NO_KEY_UPDATE` reload. The resulting document id is pre-generated and saved on the row when the message is claimed, so a retry after a crash reuses it.
  - **Retries**: The task uses `attempts: 4`, meaning one try plus three retries (FR-027), with exponential `backoff` starting at 10 s. `onFailed` (BaseTask's "all attempts exhausted" hook) marks the row `failed` with reason `processing_error`. Permanent problems such as parse errors, size limits or an unknown sender return a terminal status straight away without throwing, so they never stall the queue.
  - **Confirmation**: The confirmation email is scheduled from `afterCommit` and scheduled non-fatally, as AGENTS.md requires.
- **Rationale**: Message-ID is stable across provider retries and To/Cc duplicates, and the provider id covers messages that lack one. The database constraint plus the mutex plus the status compare-and-set gives exactly one result.
- **Alternatives considered**: A transaction-scoped advisory lock (`LockHelper`) was rejected because it would hold a connection during slow network I/O.

## R13. Loop and auto-reply protection (FR-031)

- **Decision**: Drop the message as `auto_generated` before sender matching when any of these is true:
  - `Auto-Submitted` is present and not `no`.
  - `X-Autoreply`, `X-Autorespond` or `X-Auto-Response-Suppress: All` is present.
  - `Precedence` is `bulk`, `junk` or `auto_reply`. `list` is **not** dropped, so mailing-list forwards still file (SC-006).
  - `Content-Type` is `multipart/report`.
  - The envelope sender is empty (`<>`).
  - `From` equals `SMTP_FROM_EMAIL`.
  - `Message-ID` ends with `@<Notification.emailMessageId base domain>`.

  Confirmation emails send `Auto-Submitted: auto-replied` (RFC 3834). This means adding an optional `headers` field to `mailer.sendMail` and the `BaseEmail` hook.
- **Rationale**: These are the standard RFC 3834 signals plus Outline's own identity. They are cheap and avoid confirmation loops.
- **Alternatives considered**: Adding `Auto-Submitted` to every Outline email was rejected. It is a broader behavior change, and some clients hide such mail.

## R14. Reply-text extraction (FR-020)

- **Decision**: The spec's assumption of existing "reply-text parsing" does not match the codebase, which has no such utility or dependency. Add `server/utils/EmailReplyParser.ts`, a small in-house parser.
  - **Input**: Prefer `text/plain`. Otherwise use mailparser's derived `text` from the HTML part.
  - **Stripping**: Normalize line endings, then cut at the first line matching any of these:
    - A quote header: `On … wrote:` in multiple languages, including the line-wrapped variant.
    - `-----Original Message-----`.
    - An Outlook header block: `From:` followed within 4 lines by `Sent:` or `Date:`, then `To:` and `Subject:`.
    - A Gmail-forward separator.
    - A `>`-quoted block that runs to the end.
  - **Signature**: Cut at a `-- ` signature separator and at common mobile signatures ("Sent from my …").
  - **Cleanup**: Trim.

  The result becomes comment data as plain-text paragraphs, one per non-empty block, built directly as ProseMirror JSON for the comment schema. It is **not** parsed as Markdown and remote images are **not** fetched. An empty result logs `empty_reply` and posts nothing.
- **Rationale**: Building plain paragraphs avoids reply text triggering remote fetches or unexpected Markdown structure. An in-house parser avoids adding an unmaintained dependency and can be covered with fixture tests from Gmail, Outlook, Apple Mail and mobile clients.
- **Alternatives considered**: `email-reply-parser` (npm) is unmaintained and English-only. `planer` is a CoffeeScript-era port.

## R15. Comment creation path (FR-020, FR-029)

- **Decision**: Extract the non-anchored branch of `comments.create` into `server/commands/commentCreator.ts`. It covers authorization, `Comment.createWithCtx` and the reaction/notification event flow, and the route then calls it (AGENTS.md: keep routes thin). The email reply path calls it with `createContext({ user: sender, authType: AuthenticationType.EMAIL, transaction })`. If the parent thread is resolved, the same transaction calls `comment.unresolve()` and `saveWithCtx`, so the normal `comments.unresolve` event and websocket update are emitted. Reopening is authorized by the reply itself rather than by `update` on the document. This follows the spec's resolution of open question 1, and in-app resolve/unresolve permissions are unchanged. If `parentCommentId` points to a reply instead of a thread root, the token is rejected.
- **Rationale**: This keeps notifications, websockets and events identical to in-app replies, and the `authType` marks them as coming from email.
- **Alternatives considered**: Calling the HTTP route internally was rejected as an anti-pattern.

## R16. "Marked as coming from email" (FR-029)

- **Decision**: Add `AuthenticationType.EMAIL = "email"` to `shared/types/auth.ts`. `events.authType` is a `varchar(255)` in the database (`server/migrations/baseline/schema.sql`), so the Sequelize `DataType.ENUM` declaration needs no migration. `Revision.sourceMetadata.authType` already records the context type. Pages created by email also set `Document.sourceMetadata.createdByName` (the sender's name), plus two new optional fields: `emailSourceId` and `emailVerified`.
- **Rationale**: This reuses existing provenance fields. `DocumentMeta` can render "Sent by … via email (unverified)" without an extra request.
- **Alternatives considered**: A new `events.source` column would duplicate `authType`.

## R17. Feature gating (FR-022)

- **Decision**: `InboundEmailHelper.isEnabledForTeam(team)` returns true when all of these hold:
  - `INBOUND_EMAIL_PROVIDER` and `INBOUND_EMAIL_DOMAIN` are configured.
  - `team.getPreference(TeamPreference.InboundEmail) !== false`. The new preference is on by default and admins toggle it in Settings → Preferences.
  - On cloud (`env.isCloudHosted`), `team.getFlag(TeamFlag.InboundEmail)` is set. `TeamFlag` is the existing internal, staff-only per-workspace flag mechanism.

  A public env value, `INBOUND_EMAIL_ENABLED` (`@Public`, derived from the provider and domain), lets the client hide all UI when the instance isn't configured (Story 6, scenario 1). All endpoints and the processing task re-check the helper at use time, so a workspace that turns the feature off drops all mail (`feature_disabled`, shown in the log as "Address turned off").
- **Rationale**: There is no generic feature-flag service in the codebase. `TeamFlag` is the closest existing mechanism and is invisible to customers.
- **Alternatives considered**: An env allowlist of team ids is less operable for the cloud team.

## R18. Rate and size limits (FR-030), with defaults

These defaults resolve the spec's deferred "Rate limits and size limits" assumption. All of them can be configured with environment variables.

| Limit | Env var | Default | Notes |
|---|---|---|---|
| Overall message size | `INBOUND_EMAIL_MAX_MESSAGE_SIZE` | 31457280 (30 MB) | Below SES's 40 MB, above Mailgun's 25 MB. Enforced while streaming. |
| Attachments per message | `INBOUND_EMAIL_MAX_ATTACHMENTS` | 25 | Further parts are skipped and listed. |
| Linked images fetched per message | `INBOUND_EMAIL_MAX_LINKED_IMAGES` | 20 | Further images stay as links. |
| Messages per address per minute | `INBOUND_EMAIL_RATE_LIMIT_ADDRESS` | 30 | `RateLimiterRedis` on `Redis.ephemeralClient`. |
| Messages per sender per minute | `INBOUND_EMAIL_RATE_LIMIT_SENDER` | 20 | Keyed by the lowercased `From`. |
| Webhook requests per IP | n/a | `OneThousandPerHour` | Existing strategy. |

- Per-file attachment size uses the existing `FILE_STORAGE_UPLOAD_MAX_SIZE`, the workspace upload limit.
- A rate-limited message is logged as `dropped` with reason `rate_limited`.
- **Rationale**: These values sit comfortably above the PRD's usage patterns (bursts from a shared team mailbox) and keep worker memory bounded, since mailparser buffers the whole message.

## R19. Delivery log and retention (FR-028)

- **Decision**: `InboundMessage` rows are the delivery log. `inboundMessages.list` returns rows for one collection's current and retired addresses, newest first, with pagination. It is authorized by `manageEmail` on the collection. The page link is presented only when `can(viewer, "read", document)`. The `CleanupInboundMessagesTask` cron task (daily, partitioned like `CleanupWebhookDeliveriesTask`) hard-deletes rows older than 30 days. The originals live on `DocumentEmailSource`, which keeps `inboundMessageId` with `ON DELETE SET NULL`, so cleanup does not affect "View original message".
- **Display mapping**:
  - `filed` → Filed
  - `appended` → Added to page
  - `dropped` + `unknown_sender` → Unknown sender
  - `dropped` + `address_inactive` or `feature_disabled` → Address turned off
  - Every other `dropped` reason, and every `failed` reason, → Failed, with a reason label
- **Rationale**: The log stays to exactly the five outcomes the spec lists, while still saying why something failed.

## R20. Logging (FR-033)

- **Decision**: All plugin logging goes through `Logger.info/warn/error("inbound-email", …)` with `{ provider, providerRequestId, messageIdHash, inboundMessageId, recipientToken: "<redacted>" }`. It never logs subjects, bodies, attachments, signatures, tokens or API keys. Spans use `traceFunction`. The existing log sanitization already filters credential-named keys.

## R21. Client UI placement

- **Decision**:
  - **Collection menu**: `app/actions/definitions/collections.tsx` gains `copyCollectionEmailAddress` (visible when the address exists and the user can read) and `openCollectionEmailSettings` (visible with `manageEmail`). The dialog `app/components/CollectionEmail/CollectionEmailDialog.tsx` has a toggle, the address with a copy button, regenerate, and a "Recent messages" tab.
  - **Overview footer**: `app/scenes/Collection/components/Overview.tsx` shows "Send email to this collection".
  - **Page attribution**: `app/components/DocumentMeta.tsx` renders "Sent by … via email" and a "View original message" link to the authorized endpoint.
  - **Preference**: Settings → Preferences gets the workspace toggle.
  - **State**: A `CollectionEmailAddressesStore` is keyed by `collectionId` (`observable.map`) and lazily fetched with `KeyedCoalescedFetch` (AGENTS.md). An `InboundMessagesStore` holds the paginated log.
- **Why not the collection presenter**: The address is **not** added to the collection presenter. `presentCollection` output also goes into JSON exports (`ExportJSONTask`) and websocket payloads, so the address would leak beyond live readers. Fetching it on demand through `collectionEmailAddresses.info`, which checks `read`, is the controlled path (FR-003).
- **Alternatives considered**: A presenter field was rejected for the export leak described above.
