# Phase 0 Research: Email to Outline

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

This document resolves the open technical choices in the specification and records what the existing codebase already provides. Each entry follows Decision, Rationale, Alternatives considered.

Codebase facts that shaped these decisions were checked by reading the files named in each entry.

## R1. Provider authentication and transport

**Decision**: Each provider has its own inbound endpoint, authenticated by the provider's own signing scheme. Both are handled in `server/utils/inboundEmail/providers/`.

- **Mailgun**: the route uses the *forward* action, so the POST carries the raw MIME in the `body-mime` form field along with `timestamp`, `token` and `signature`. The signature is HMAC-SHA256 over `timestamp + token` with the Mailgun signing key. The timestamp must be within 24 hours (FR-033). Each `token` is recorded in Redis with `SET NX` and a TTL of 24 hours, so a replayed notification is rejected.
- **Amazon SES**: an SES receipt rule stores the raw message in an S3 bucket and publishes an SNS notification. Outline verifies the SNS message signature (SignatureVersion 1 uses SHA1 and 2 uses SHA256, over the canonical string for the message type). The `SigningCertURL` must be `https` on a host matching `sns.<region>.amazonaws.com`. `SubscriptionConfirmation` is confirmed by fetching `SubscribeURL` under the same host rule. Outline then reads the raw message from the bucket and object key named in the notification.

**Rationale**: Mailgun's signature covers form fields, not the raw body, so the existing `validateWebhook` middleware (which HMACs the raw body) does not fit. Mailgun's forward action delivers the MIME in the request, so there is no second authenticated fetch. For SES, SNS messages are limited to 256 KB, so raw content cannot travel in the notification. S3 storage is the standard pattern and the S3 client is already installed.

**Alternatives considered**:
- Mailgun *store and notify*: requires an authenticated follow-up fetch of `message-url` and adds a second failure point. Rejected.
- Comparing SNS `TopicArn` to a configured value: FR-043 requires that no topic identifier be needed. The signature proves the message came from SNS. The raw message is then read only from the configured bucket and object key, which an attacker outside the operator's AWS account cannot write to. Operators may optionally set a topic ARN, but it is not required.
- Using `validateWebhook` with HMAC of the body: does not apply to Mailgun's field-based signature.

## R2. Body parsing for the webhook routes

**Decision**: Name the routes `inboundEmails.mailgun.webhooks` and `inboundEmails.ses.webhooks`. The existing `webhookPath = /\.webhooks$/` in `server/routes/api/index.ts` then selects the raw-body parser with `includeUnparsed: true`, with no change to the parser setup. SNS sends `text/plain` bodies, so the SES handler parses `ctx.request.rawBody` as JSON itself.

**Rationale**: The parser switch already exists and is documented ("Webhook signatures cover the exact bytes sent"). Reusing the naming convention keeps the change small.

**Alternatives considered**: Adding a second regex or a path allowlist. Rejected as unnecessary duplication.

## R3. Request size limits

**Decision**: Inbound routes do not use the shared `formidable` `maxFileSize`, which is derived from `FILE_STORAGE_UPLOAD_MAX_SIZE` and is sized for attachments. The inbound raw message limit is `INBOUND_EMAIL_MAX_MESSAGE_SIZE` (default 40 MiB, matching SES's maximum message size). The webhook handler reads the body with a byte limit while consuming it. The limit is enforced by the body parser for these routes, which is a change to the `webhookBodyParser` options for paths matching `inboundEmails.`. Messages over the limit get a `Failed` log entry with reason "Message too large" when the provider still delivers a notification. The raw message is never truncated.

**Rationale**: Attachments and whole messages have different limits. Treating a truncated message as valid is prohibited by the spec.

**Alternatives considered**: Reusing `FILE_STORAGE_UPLOAD_MAX_SIZE` for messages. Rejected because attachments and messages would be coupled and the spec asks for a clear message-size failure.

**Open item**: Confirm in the implementation spike that koa-body's limit applies to the multipart `body-mime` field the way the plan assumes. If the parser truncates instead of failing, the handler must check the declared size first.

## R4. Storage of raw messages and the original-message view

**Decision**: On receipt, the raw MIME is written to private file storage under `inbound-emails/<inboundMessageId>.eml` before the task is enqueued. The `InboundMessage` row stores the key. The original message is viewed through `inboundMessages.original` (or an equivalent document-scoped read), which checks `read` on the page through the existing document policy and streams the stored file. It is not a page attachment and it is not fetchable without authentication.

**Rationale**: The spec requires the original to be viewable only by people who can read the page (FR-014, SC-007). The existing attachment policy is owner or admin only and would not match. The PRD's upload-preset approach is explicitly rejected by the spec's assumption section. Persisting the raw message first means retries do not depend on the provider resending it.

**Alternatives considered**:
- Storing the original as an `Attachment` with a new preset: rejected because `attachment.ts` policy restricts reads to owner or admin, and the attachment list would show the original.
- Storing it in the database: rejected for size and because it would copy large blobs into Postgres.

## R5. Idempotency and deduplication

**Decision**: `inbound_messages` has a unique key `dedupe_key`, computed as SHA-256 of the normalized RFC `Message-ID` (or the SES message id when the header is absent), the recipient address, and the message purpose (`new`, `append`, `reply`). Insertion uses `ON CONFLICT DO NOTHING`. A redelivered message finds the existing row and returns 200 without a second page, append or comment (FR-035, SC-009).

The task moves the row through `Received`, `Processing`, and a terminal state under a row lock (`LOCK.NO_KEY_UPDATE` on the message row). Terminal states are `Filed`, `Added to page`, `Replied`, `Unknown sender`, `Address turned off`, `Dropped`, and `Failed`. A terminal row is never reprocessed.

**Rationale**: Idempotency has to be enforced in the database because two deliveries can arrive concurrently. The unique key with `ON CONFLICT` is the cheapest reliable guard.

**Alternatives considered**: Redis-only dedupe with TTL. Rejected because the delivery log must be durable for 30 days and Redis eviction would allow duplicates.

## R6. Retries and failure handling

**Decision**: `InboundEmailTask` extends `BaseTask` with `attempts: 4` (one initial attempt plus three retries) and exponential backoff. The failure handler (`BaseTask` failure hook) sets the message to `Failed` with the last error summary. Expected business outcomes (unknown sender, turned-off address, permission denied) are terminal results, not errors, and are not retried.

**Rationale**: The spec asks for three retries with increasing delays and a `Failed` record. Retrying only transient failures (database, storage, provider fetch) avoids retrying a message that will never succeed.

**Alternatives considered**: Retrying inside the handler with a sleep loop. Rejected because it holds the webhook connection and blocks the worker.

## R7. Collection address format and token

**Decision**: The address local part is `<name-slug>-<token>`, where `<name-slug>` is `slugify` of the collection name truncated to 40 characters (possibly empty) and `<token>` is 10 characters from `[a-z0-9]`, generated with `crypto.randomInt` or `randomBytes`. The domain is the instance's inbound domain. Resolution uses the token alone: the last 10 characters after the final `-` of the local part before any `+`, looked up with an exact match. The slug is cosmetic and does not need to match the current collection name, so renaming a collection does not break mail.

Tokens are unique across all rows, including retired ones, so an old token is never reassigned. Regeneration sets the old row inactive and creates a new row, so the previous address is dropped immediately (FR-003).

**Rationale**: Resolving by token avoids ambiguity when slugs contain `-` and makes renames safe. Retired rows let the delivery log report "Address turned off" for mail to a regenerated address, which the spec requires.

**Alternatives considered**:
- Resolving by the slug part: breaks on renames and on collisions between slugs.
- Storing the address on the collection row: cannot represent retired addresses for the log.

## R8. Reply address and thread identity

**Decision**: The reply address is `reply.<token>@<inbound domain>`, where `token` is the first 20 hex characters of `HMAC-SHA256(env.SECRET_KEY, "inbound-reply:" + threadRootCommentId)`. The thread root is the top-level comment (the `parentCommentId` of the new comment, or the comment itself). Every recipient of the same thread gets the same address (FR-027). The address stays valid while the comment exists and the feature is on (FR-027). It carries no user identity (spec key entity). The `.` separator cannot be produced by slugify, so it does not collide with collection addresses.

**Rationale**: A deterministic HMAC needs no migration, no stored token and no cleanup, and it is not guessable without the server secret. The actual authorization is the sender match plus commenting policy, so an address alone grants nothing.

**Alternatives considered**:
- Storing a random token on the comment: requires a migration and a backfill for existing comments. Rejected because the HMAC gives the same guarantees without it.
- Using the raw comment UUID: works but is guessable from public IDs in the UI. Rejected.

**Consequence**: Rotating `SECRET_KEY` invalidates existing reply addresses. This must be documented in the operator guide.

## R9. Reply-To conflict with existing behavior

**Decision**: `CommentCreatedEmail.replyTo` currently sets `Reply-To` to the commenter's email when the recipient can read that email (`can(user, "readEmail", actor)`). When the workspace's inbound email preference is on and the feature is available, the thread reply address replaces that header. When it is off, the existing behavior is unchanged. `CommentMentionedEmail` gets the same rule.

**Rationale**: The spec requires the reply address in every comment notification, and it also says existing behavior is unchanged apart from the added reply address. Replacing `Reply-To` only in the enabled case keeps the disabled path identical and tested. The commenter's address is no longer a `Reply-To` when the feature is on, which is an accepted change that the plan records for the user.

**Alternatives considered**: Adding a custom header (for example `X-Outline-Reply`). Rejected because mail clients do not use custom headers to reply.

**Open item**: The spec says "Reply-To" is not mandated. If product prefers to keep the commenter address in `Reply-To`, the reply address can be placed in a separate `To` alias, but that would break the reply flow in most clients. Decision recorded here; revisit if product disagrees.

## R10. Sender identity and authorization

**Decision**: The sender is the `From` address, lower-cased and matched against `User.email` for active users (`suspendedAt` null, not deleted) in the address's team (FR-020). The match is a case-insensitive equality on the team's users; no prefix or domain matching.

- If the sender can create pages in the collection (the existing `createDocument` ability, the same check used by `documents.create`), the page or append is attributed to the sender.
- If the sender can only read the collection (FR-022), the page is created as the address owner (who must still be an active collection manager, otherwise the message is dropped as "Address turned off" with the reason recorded), and the header reads "Sent by <name> via email".
- Senders who cannot read the collection are dropped (FR-024).
- Mail checks are recorded and do not block (FR-034). The spec's spoofing risk is accepted for this release. Planning notes that requiring a passing DMARC check for viewer-created pages is an option the spec asks planning to consider. Decision: **not** required in this release, to match the spec's product decision, and the delivery log shows the checks. This is revisited with product after the first release.

**Rationale**: Reusing the existing create policy keeps permission logic in one place. The owner-attribution fallback follows FR-022.

## R11. Appending to existing pages

**Decision**: An append adds a heading with the sent date and subject, followed by the converted body, at the bottom of the document's collaborative state. It never edits or deletes existing content. The command takes a row lock on the document (`LOCK.NO_KEY_UPDATE`, `lock.of` the document model) and applies the new nodes to the Yjs state with `DocumentHelper`, so concurrent editors are not overwritten. It works regardless of sharing or edit settings (FR-018), because authorization is evaluated once for the sender's read access (FR-019), not for editing.

The date is formatted in the workspace's timezone (spec assumption). The team timezone field name is not confirmed in this repository's team model and must be located during implementation.

**Rationale**: Writing through the server's collaborative state path keeps connected editors in sync. A row lock prevents interleaving with the first-editor initialization described in AGENTS.md.

**Alternatives considered**: Rewriting the whole document content. Rejected because it can drop concurrent edits and violates FR-018.

## R12. HTML conversion and sanitization

**Decision**: HTML bodies are converted with `DocumentConverter.htmlToProsemirror` (the same path as the HTML importer, which already drops `script`, `style`, `title`, `head`, `meta` and `link`). Plain-text-only messages are split into paragraphs on blank lines and escaped. Link `href` and image `src` values are passed through `sanitizeUrl` (from `shared/utils/urls.ts`), and unsafe protocols (anything other than `http`, `https`, `mailto`, relative) are removed (FR-015).

Attachments are stored through `attachmentCreator` with the `DocumentAttachment` preset. Embedded images (`cid:` references in `mailparser` output) are stored as page attachments. Linked images are fetched through `server/utils/fetch.ts` with a timeout and a byte limit enforced during read (AGENTS.md rule on untrusted bodies). The link is kept as the original URL if the fetch fails (FR-012).

**Rationale**: Reusing the importer's conversion matches FR-010 exactly. Sanitization and fetching reuse existing guarded helpers.

## R13. Linked image fetching and private networks

**Decision**: Linked images are fetched only for absolute `http`/`https` URLs with a hostname (AGENTS.md rule for import attachments, which also applies here). The fetch uses the instance's existing outbound settings (`ALLOWED_PRIVATE_IP_ADDRESSES` and proxy configuration in `server/utils/fetch.ts`). Cloud deployments use the defaults, which block private addresses. The spec's open question about cloud reaching internal addresses is resolved as: cloud does **not** reach internal addresses, because `ALLOWED_PRIVATE_IP_ADDRESSES` is unset on cloud. The implementation must add a test that a private-address link is left unchanged when the allowlist is empty.

**Rationale**: Reuses the SSRF-protected path and matches the spec's cloud and self-hosted split.

## R14. Feature availability and rollout

**Decision**:

- The repository has no general feature-flag system (no matches for `featureFlag`, `rollout` or similar in `server/` or `shared/`). The rollout gate is therefore environment configuration:
  - `INBOUND_EMAIL_PROVIDER` (`ses` or `mailgun`), `INBOUND_EMAIL_DOMAIN`, and the provider credentials. With these unset, the feature is off (FR-041), and the UI does not offer it (spec User Story 7).
  - On cloud (`env.isCloudHosted`), an additional `INBOUND_EMAIL_ROLLOUT_TEAM_IDS` allowlist controls which workspaces get the feature (FR-042).
- The workspace administrator's switch is a team preference `TeamPreference.InboundEmail` (default on when the environment allows the feature). When off, all mail to the workspace's addresses is dropped and reply addresses are no longer added to new notifications (FR-007).

**Rationale**: Environment variables are the only existing mechanism for operator-controlled, per-deployment toggles and need no new infrastructure. A team preference reuses the existing preference enum and JSON column with no migration.

**Alternatives considered**: Introducing a feature-flag service. Rejected as out of proportion for one release.

## R15. Delivery log and retention

**Decision**: The delivery log is the `inbound_messages` table filtered by collection. Entries are kept for 30 days by `CleanupOldInboundMessagesTask`, which also deletes the stored raw message for dropped and failed entries. Filed messages keep their raw message as long as the page exists (spec assumption), so the cleanup task skips rows whose `documentId` is set and whose document still exists. Access is limited to collection managers and team admins through a new policy (FR-038).

**Rationale**: Follows the existing `CleanupOld*` task pattern. Separating log and raw-message retention matches the spec's retention statement.

## R16. Confirmation emails

**Decision**: A new template `InboundEmailFiledEmail` is sent to the sender's account email after each filed or appended message. It includes the page title and a link, and for appends it quotes the paragraph above the new section. The template's `beforeSend` reloads the recipient and returns false when the user is missing or suspended (AGENTS.md rule for email sending). Confirmations are not subscription-controlled, so no subscription check applies.

**Rationale**: Confirmations are a product requirement (FR-025). The `beforeSend` check follows the repository's email rule.

## R17. Reply quoting and signature removal

**Decision**: `server/utils/inboundEmail/stripReply.ts` removes, in order: lines beginning with `>`; everything from a recognized reply header onward (for example "On <date> ... wrote:", "-----Original Message-----", or a block beginning with `From:`, `Sent:` and `Subject:` lines); and a trailing signature delimited by a line that is exactly `-- ` or `--`. For HTML replies, the same rules apply to text extracted by `mailparser` after removing `blockquote` elements.

**Rationale**: Well-known rules cover the common clients, and the spec's acceptance scenario uses quoted text plus signature. Tests cover Gmail, Outlook and Apple Mail reply shapes using fixtures.

**Alternatives considered**: A third-party reply-parsing library. Rejected because none is already in the repository and a new dependency needs review; the rules above are small and testable.

## R18. Comment creation shared with email replies

**Decision**: Extract the body of `comments.create` (permission check via `commentingEnabled` and `authorize(user, "comment", document)`, text parsing, anchor handling and notification scheduling) into `server/commands/commentCreator.ts`. The route calls it, and the email reply path calls it with the sender as the actor. A reply to a resolved thread first unresolves the root comment (existing `resolvedAt` and `resolvedById` fields, the same change `comments.unresolve` makes) inside the same transaction (FR-030). A reply to a deleted comment or thread is recorded as `Failed` with the reason (spec edge case).

**Rationale**: Sharing one command guarantees identical rules for API and email (FR-029) and keeps the route thin, as AGENTS.md requires.

## R19. Provenance and activity

**Decision**: Pages and appends record the email source in `Document.sourceMetadata` (existing JSON column, extended in `shared/types/attachments.ts` with an `inboundEmail` object: message id, sender id, sender name). Comments get a new nullable `sourceMetadata` JSONB column with the same shape. Events for these actions carry `data.source = "email"` so the activity feed can show them (FR-039). The revision and history record the acting user, which is the sender or the address owner.

**Rationale**: Reuses an existing column for documents and adds the minimum for comments. `Event.data` is already exposed to clients and documented for display metadata.

## R20. Timeouts and processing budget

**Decision**: Webhook acknowledgement is limited to authentication, the raw write, and the `InboundMessage` insert. Processing runs in the worker. Timing budget for SC-001 (30 seconds median): provider delivery plus a worker pick-up, plus image fetches with a 5-second timeout each and a total cap of 15 seconds for all linked images. Linked images that exceed the cap are kept as original links (FR-012).

## Summary of Unknowns Resolved

| Spec item | Resolution |
|-----------|------------|
| Provider verification | R1 |
| Raw body for webhooks | R2 |
| Message size | R3 |
| Original message storage | R4 |
| Duplicates and retries | R5, R6 |
| Address and token | R7 |
| Reply address | R8 |
| Existing Reply-To conflict | R9 |
| Sender identity and viewer attribution | R10 |
| Appends | R11 |
| HTML conversion | R12 |
| Private-network images, cloud default | R13 |
| Rollout gate | R14 |
| Retention | R15 |
| Confirmation | R16 |
| Quoting | R17 |
| Comment sharing | R18 |
| Provenance | R19 |
| Timing | R20 |

## Items To Verify During Implementation

These are facts the plan relies on that were not confirmed by reading code in this pass:

- Exact Mailgun forward field names and the maximum size of `body-mime` on forward routes.
- Exact SES receipt verdict field names in the notification payload (`spfVerdict`, `dkimVerdict`, `dmarcVerdict`).
- Whether `preset` and other `Attachment` string columns are enum-constrained in the database (affects whether new presets need a migration).
- The team timezone field used for dates in headings.
- The location of the collection overview and document header components under `app/scenes`.
