# Phase 0 Research: Email to Outline

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Each item below is a decision with its rationale and the alternatives considered. Items marked **Spec correction** contradict an assumption in `spec.md`; the plan follows the repository, and the spec should be updated at the design review.

## R1. Inbound provider integration

- **Decision**: Support two adapters behind one interface. Amazon SES receives mail through a receipt rule that publishes to SNS and stores the raw message in S3 when it is too large for the SNS payload. Mailgun receives mail through a route with the "forward" action, which POSTs multipart form data including `body-mime`, plus a `message-url` for the stored copy.
- **Rationale**: The PRD fixes these two providers as the only scope. Both can be driven over HTTPS webhooks, which matches the existing `server/routes/api/` model.
- **Alternatives considered**: SMTP ingestion by running an MTA inside Outline (rejected: new long-running service, outside the Koa/Bull architecture). A single generic MIME webhook (rejected: neither provider sends that shape, and the spec requires provider signature checks).

## R2. Signature verification and webhook acknowledgement

- **Decision**:
  - **SES**: For `SubscriptionConfirmation` and `Notification`, verify the RSA signature over the canonical string for the message type, using `SignatureVersion` 1 (SHA1) or 2 (SHA256). The `SigningCertURL` must match `^https://sns\.[a-z0-9-]+\.amazonaws\.com(\.cn)?/`. Certificates are cached in memory per URL, with a size cap. The `SubscribeURL` is fetched only after the same host check. If `INBOUND_EMAIL_SES_TOPIC_ARN` is set, the `TopicArn` must match it.
  - **Mailgun**: Compute HMAC-SHA256 of `timestamp + token` with the signing key and compare with `timingSafeEqual` (`server/utils/crypto.ts` has `safeEqual`). Reject if `timestamp` is more than 24 hours old. Record `token` in Redis `ephemeralClient` with `SET NX` for 24 hours to reject replays.
  - Both handlers persist one `InboundMessage` row and call `ProcessInboundEmailTask.scheduleOptional` after commit, then return 200. Parsing and fetching happen in the task.
- **Rationale**: FR-032, FR-033 and FR-034 require signature checks before storage, and quick acknowledgement so providers do not retry. `validateWebhook` exists but is built for HMAC over the raw body; Mailgun can reuse its `hmacSign` option only partly, so a provider-specific check is clearer.
- **Alternatives considered**: Verifying SES with the AWS SDK's SNS validator (rejected: adds a dependency for a short RSA check, and the host allow-list is still needed). Processing inline before acknowledging (rejected: slow S3 and image fetches would trigger provider retries).

## R3. MIME parsing

- **Decision**: Use `mailparser` (`simpleParser`), already a dependency with `@types/mailparser`. Build a normalized `InboundMessageDTO` with sender, recipients, subject, text, HTML, attachments and `Content-ID`-keyed embedded images. Check `Auto-Submitted` and `Precedence: bulk` headers and drop automated mail without reply.
- **Rationale**: Already in use and typed. Auto-submitted checks prevent mail loops, which the spec mentions only implicitly.
- **Alternatives considered**: `nodemailer`'s address parser alone (rejected: no body or attachment parsing).

## R4. Quoted text and signature removal (Spec correction)

- **Decision**: Add `email-reply-parser` as a new dependency, installed with `yarn add` and pinned to the current 2.x line. Apply it to the plain-text body, and to the HTML body converted to text, to strip quoted replies and signatures.
- **Rationale**: The spec's dependency list says "the existing reply-parsing library". No such library is in `package.json`, `yarn.lock` or source (`grep` for reply-parser and similar returns nothing). Adding one small, widely used parser is cheaper than writing and maintaining a heuristic corpus.
- **Alternatives considered**: A custom stripper keyed on `>` quoting, `On ... wrote:` and `--` signature markers (rejected: many clients and languages). Keeping the full text unstripped (rejected: violates the User Story 3 acceptance criteria).

## R5. HTML body conversion

- **Decision**: Reuse `DocumentConverter.convert(html, "message.html", "text/html", { extractTitle: false })` (`server/converters/DocumentConverter.ts`) to produce the ProseMirror document, which is then serialized as the page content. Plain-text bodies go through the same converter with `text/plain`. The subject is used as the title directly, so H1 extraction is off.
- **Rationale**: FR-006 asks for the same conversion the HTML importer uses, and `extractTitle: false` keeps the subject authoritative (the spec's "Re:" and "Fwd:" rule).
- **Alternatives considered**: Calling `htmlToProsemirror` directly (rejected: bypasses `HtmlPreprocessor`, which the importer relies on).

## R6. Attachments and access (Spec correction)

- **Decision**: Attachments and copied images use `attachmentCreator` with `acl: "private"`, and `documentId` set to the new page. Add `attachments.sourceInboundMessageId` (nullable, indexed). In `server/routes/api/attachments/attachments.ts`, for attachments with a source inbound message, check `can(user, "read", document)` on the attachment's document before redirecting. Other attachments keep their current behaviour.
- **Rationale**: The current `attachments.redirect` checks only team membership for private attachments (`attachment.isPrivate && attachment.teamId !== user?.teamId`). Under that rule, an email attachment would be readable by any workspace member, which breaks FR-040 and SC-005. A scoped check limits the change to email-origin attachments and avoids altering every attachment.
- **Alternatives considered**: Checking document read access for every attachment with a `documentId` (rejected: changes existing behaviour for all uploads, and not in scope). A separate signed route per email attachment (rejected: the spec prefers direct access checks, and it adds a signing path).

## R7. Original message storage and delivery

- **Decision**: Store the raw message in private file storage under a key owned by the `InboundMessage` row (`originalKey`). Serve it through `documents.originalMessage`, which checks `can(user, "read", document)` and streams the object with `Content-Type: message/rfc822` and no redirect. The PRD's public upload preset (profile-picture style) is not used.
- **Rationale**: The spec's privacy assumption rules out public or long-lived signed links for originals. A streamed, policy-checked response keeps access identical to the page (FR-040) and removes the signed-link round trip.
- **Alternatives considered**: Storing originals as attachments (rejected: they would appear as file blocks and in attachment totals). Signed private URLs (rejected: a link outlives access changes).

## R8. Linked image copy

- **Decision**: For each `http:` or `https:` image URL in the HTML body (max 20 per message), fetch through `server/utils/fetch.ts` with `allowPrivateIPAddress: true`, matching the identity-provider discovery path in `server/utils/oauth.ts`. Use a 10-second timeout and a 10 MiB cap enforced while reading. Require an `image/*` content type. Store the result as an email-origin attachment and rewrite the link to the canonical attachment redirect URL, not a signed URL. Keep the original link on any failure and record "not copied" in the outcome details. Fetch concurrently (8 at a time) with `Promise.allSettled`.
- **Rationale**: FR-009 requires private-network support for self-hosted installs, which the existing `allowPrivateIPAddress` path already provides. Redirecting to canonical attachment URLs follows the repository rule against persisting expiring URLs.
- **Alternatives considered**: Relying on the existing `UploadAttachmentFromUrlTask` (rejected: it is asynchronous, and the document must not be saved with the external link if the copy later succeeds). Allowing any scheme (rejected: FR-009).

## R9. Reply address and thread token

- **Decision**: The reply address is `<token>@<inbound domain>`, where the token has no hyphens: `hex(commentId uuid without dashes) + hex(HMAC-SHA256(key, teamId + commentId) truncated to 16 bytes)`, 64 hex characters in total. The key is derived from `SECRET_KEY` with a fixed purpose label. A message is routed as a reply when its local part (before any `+`) contains no hyphen. Collection local parts always contain a hyphen (`<slug>-<token>`), so the two forms cannot collide. On receipt, the HMAC is recomputed with the comment's own `teamId`, compared with `safeEqual`, and the comment and its workspace are loaded. A token from another workspace fails the HMAC check.
- **Rationale**: FR-026 requires one address per thread that stays valid for the thread's life with no stored record. Deriving it from the root comment and the workspace meets this and keeps FR-026's workspace scoping.
- **Alternatives considered**: A table of reply addresses (rejected: the spec says the reply address is not stored as its own record). Per-notification tokens (rejected: FR-026). Base64url tokens (rejected: hyphens in the token would collide with collection local parts).

## R10. Deduplication and retries

- **Decision**:
  - `inbound_messages.dedupeKey` is `<recipient local-part routing key>|<provider message id>` and is unique when non-null. The first delivery sets the key. Later deliveries of the same message to the same address insert a row with `outcome = Duplicate` and a null `dedupeKey`. Each address is handled independently (spec edge case).
  - `ProcessInboundEmailTask` uses `attempts: 3` with exponential backoff, as `UploadAttachmentFromUrlTask` does. `onFailed` sets the row to `Failed` with the reason and sends no confirmation.
  - Comment creation for replies is idempotent through the row: the reply command checks the row's `commentId` before creating a comment.
- **Rationale**: Satisfies FR-036, FR-038 and FR-039 with existing task machinery.
- **Alternatives considered**: Bull `jobId` as the only dedupe (rejected: it only holds while the job is queued or active, not for the 30-day log).

## R11. Feature availability and rollout (Spec correction)

- **Decision**:
  - **Operator availability**: the feature is available only when `INBOUND_EMAIL_PROVIDER` (`ses` or `mailgun`) and `INBOUND_EMAIL_DOMAIN` are set and valid. Otherwise the collection email UI shows "unavailable" and address creation is refused (FR-031).
  - **Cloud rollout**: an optional `INBOUND_EMAIL_TEAM_ALLOWLIST` (comma-separated team IDs, empty means all) gates new address creation and reply addresses during beta.
  - **Workspace control**: a team preference `InboundEmail` in `shared/types/team.ts`, default `true` in `TeamPreferenceDefaults` (FR-035).
- **Rationale**: The repository has no feature-flag service (`grep` finds none in `server/` or `shared/`). Environment and preference gates cover the spec's requirements without inventing a flag system.
- **Alternatives considered**: Introducing a feature-flag table (rejected: out of scope, a platform change). Hard-coding cloud availability (rejected: not configurable for beta).

## R12. Ordering and concurrency for appends

- **Decision**: `inboundEmailAppender` loads the target document with a row lock (`FOR NO KEY UPDATE`, using `LOCK.NO_KEY_UPDATE` and `lock.of` for any included joins, per AGENTS.md), reads the collaborative state, appends the section through `DocumentHelper.applyToState`, and saves the revision and event inside the same transaction. The append section is a heading with date and subject, then the converted body, attributed to the sender.
- **Rationale**: Avoids lost updates with concurrent editors and first-editor initialisation (AGENTS.md collaboration rules). Existing content is never rewritten (FR-013).
- **Alternatives considered**: Calling `documentUpdater` with full text (rejected: rewrites existing content through a text round-trip and risks dropping collaborative state).

## R13. Event and history attribution

- **Decision**: The document-level events from the new-page and append paths use the matched sender as actor when the actor is a team member (`ctx.user`), and `data.source = "email"` on the event (`server/models/Event.ts` `data` column). For viewer-sent mail the page creator is the address owner (`createdById`), while the events record the sender (FR-021, FR-041).
- **Rationale**: FR-041 needs history and activity feed attribution to the sender, and the spec asks for a visible email source marker. Using the existing `data` column avoids a migration.
- **Alternatives considered**: A new event type (rejected: needs processor and UI changes across the activity feed).

## R14. Page header marker

- **Decision**: Store the most recent email attribution in `Document.sourceMetadata` under `email: { senderId, senderName, at, messageId }`, and show "Sent by <senderName> via email" in `app/components/DocumentMeta.tsx`. Append updates the key.
- **Rationale**: `sourceMetadata` already exists as JSONB and carries import attribution, so no migration is needed. The header reads one value per page.
- **Alternatives considered**: A join on `inbound_messages` for every header render (rejected: an extra query on every document load, and the log is purged after 30 days, while the header must persist).

## R15. Retention and cleanup

- **Decision**: `CleanupOldInboundMessagesTask` (a `CronTask`, partitioned like `CleanupOldNotificationsTask`) deletes `inbound_messages` rows older than 30 days, and deletes their `originalKey` objects from storage first (FR-037).
- **Rationale**: Matches the existing cron cleanup pattern.
- **Alternatives considered**: A database trigger (rejected: storage objects would be orphaned).

## R16. Sender matching

- **Decision**: Match `lower(User.email)` against `lower(sender)` in the owning team, with `deletedAt` null and `suspendedAt` null and the team not suspended. The migration adds a partial functional index `lower(email)` on active users.
- **Rationale**: FR-017 requires case-insensitive matching within the workspace, and the index keeps it fast. The index build uses the advisory-lock pattern from AGENTS.md if it is created concurrently.
- **Alternatives considered**: Storing a lowercase copy of email (rejected: a larger migration touching every user row).

## R17. Address format and token generation

- **Decision**: The collection local part is `<collection slug>-<token>`, where the token is 10 characters from `[a-z0-9]` generated with `crypto.randomInt`. The token is globally unique (unique index), which lets routing find the collection by token alone. The `+<page>` part is parsed as a page URL identifier (10 characters) or full slug, both resolved within the owning workspace only.
- **Rationale**: FR-001 and FR-012. A globally unique token avoids routing by slug, which can change when a collection is renamed.
- **Alternatives considered**: Routing by slug plus token (rejected: rename-sensitive).

## Open items carried into tasks

- **Operator guide** (SC-004): documentation under the existing docs site; no new Markdown in the repository root (AGENTS.md).
- **Design review 1: sender forgery risk** (spec Assumptions, "Sender identity risk"). The sender is matched on the From address, which can be forged, and mail checks (SPF, DKIM, DMARC) never block filing. A collection viewer who knows a collection address could therefore file pages attributed to a manager. Status: recorded for the security review before GA. The PRD decision is kept. Current mitigations: the sender must match an active user who can read the collection, the header shows the matched user's name rather than the From header name (see T041), and the delivery log shows the mail checks.
- **Design review 2: owner-based append authorisation** (spec Assumptions, "Append authorisation"; FR-014 and FR-015). An append is authorised by the address owner, who must be able to edit the target page, and not by the sender. A sender who can read the page but not edit it can still append (FR-014). If the owner cannot update the page, the message is filed as a new page. Status: a choice made in planning, to be reviewed. Owner resolution and fallback are in T054 and T071.
- **Design review 3: original-message privacy** (spec Assumptions, "Original message privacy"; conflict with the PRD upload preset). The PRD's public upload preset is rejected in favour of private storage served through `documents.originalMessage`, which applies the page read policy (R7, FR-010, FR-040). Status: resolved in R7 and needs confirmation at the design review. Residual risk: for SES, the bucket and object key of the provider's stored copy are kept in the row's `details`. The delivery log presenter does not return them, so they stay internal (T078).
