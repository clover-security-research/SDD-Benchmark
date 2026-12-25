# Research: Email to Outline

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

This file records the decisions taken for every open point. No one was available to answer clarifications, so each decision below was chosen by the planner. Each one can be revisited; the rationale says what would change it.

## Constitution and gates

- **Decision**: `.specify/memory/constitution.md` is still the unfilled template (placeholder tokens such as `[PRINCIPLE_1_NAME]`). No principle gates exist to evaluate.
- **Rationale**: The repository's `AGENTS.md` is the operative source of rules. The plan's Constitution Check is therefore evaluated against `AGENTS.md`, and every rule that applies is listed in plan.md under "Repository rule compliance".
- **Alternatives considered**: Stop and ask for a constitution. Rejected because the user asked for no questions.

## Inbound mail providers

- **Decision**: Support Amazon SES and Mailgun behind one adapter interface. The operator chooses one with `INBOUND_EMAIL_PROVIDER` (`ses` or `mailgun`).
- **Rationale**: The spec (Assumptions, "Inbound mail providers") names these two providers. Both are reachable from existing dependencies: `@aws-sdk/client-s3` for SES raw messages, and `fetch` through the existing server fetch helper for Mailgun.
- **Alternatives considered**: A generic SMTP receiver. Rejected: it needs an always-on MX listener, which Outline does not run today and which conflicts with FR-042's HTTP acknowledgement model.

### SES path

- **Decision**: SES receipt rule stores the raw message to an S3 bucket and publishes an SNS notification to `POST /api/inboundEmail.receive`. The webhook verifies the SNS signature (certificate URL on an `amazonaws.com` SNS host, then SHA-1/SHA-256 signature over the canonical string), answers `SubscriptionConfirmation` by fetching `SubscribeURL` (host-checked), and otherwise enqueues the message. The raw MIME is read from S3 inside the queued task.
- **Rationale**: Keeps the HTTP path to signature check plus one enqueue (FR-042). Reading S3 later avoids large SNS bodies.
- **Alternatives considered**: SES inline content in SNS. Rejected: SNS message size limits make the 25 MB rule (spec Edge Cases) unreliable.

### Mailgun path

- **Decision**: Mailgun "Store and Notify" route posts to the same endpoint with `message-url`. The webhook verifies `signature.timestamp`, `signature.token` and `signature.signature` as HMAC-SHA256 of `timestamp + token` keyed by the signing key, rejects timestamps older than 5 minutes, and records each token once in Redis with `SET NX EX` on `Redis.ephemeralClient` (replay protection). The task downloads the raw MIME from `message-url` with basic auth, only if the host is on the Mailgun API allowlist.
- **Rationale**: Mailgun's documented webhook signature scheme; the allowlist prevents the task from fetching arbitrary URLs from a request body (SSRF).
- **Verify during implementation**: the exact `Accept` header for raw MIME retrieval and the EU/US host names against the current Mailgun documentation.

### Mail checks (SPF, DKIM, DMARC)

- **Decision**: SES uses the receipt verdicts from the notification. Mailgun parses the `Authentication-Results` header of the raw message. Both are normalized to `pass | fail | none | unknown`, stored on the inbound message, and never block filing (FR-030, SC-010).
- **Rationale**: Each provider's verdict is the authoritative one for its own pipeline.

## Parsing and conversion

- **Decision**: Parse raw MIME with `mailparser` (already a dependency). Build the page body with `DocumentConverter.convert(html, "message.html", "text/html")`, the same path the HTML importer uses (FR-005). Plain-text bodies go through the same converter as Markdown-escaped text, or into a paragraph per blank-line block.
- **Rationale**: Reuses the existing import conversion, as the spec's Dependencies section requires.

- **Decision**: Quoted text and signatures in replies are removed by a small in-repo function (`stripQuotedReply`). It removes `>`-prefixed lines, blocks that follow an `On … wrote:` (and localized equivalents) line, Outlook separators (`-----Original Message-----`, underscore rules followed by `From:`), and anything after a standalone `-- ` signature delimiter.
- **Rationale**: No reply-parsing library exists in the repo. A narrow, tested function is easier to audit than a new dependency. The rules are tested against fixture messages from Gmail, Outlook and Apple Mail.
- **Alternatives considered**: `email-reply-parser`. Not in the repo; adding it means a new dependency and an upgrade path for little gain.

## Routing and addresses

- **Decision**: Collection address local part is `<collection-slug>-<token>` with optional `+<page>`. Routing parses the part before the first `+`, takes the token as the substring after the last `-`, and looks it up by the unique token. The slug is not used for routing.
- **Rationale**: Renaming a collection must not break already-published addresses, and the token alone is unique.
- **Alternatives considered**: Routing by slug plus token. Rejected: it would silently break addresses after a rename.

- **Decision**: Comment reply addresses use local part `reply.<thread-id-32-hex>.<sig-16-hex>`, where `thread-id` is the root comment id without hyphens and `sig` is the first 16 hex characters of HMAC-SHA256(key derived from `SECRET_KEY`, `"comment-reply:" + threadId`).
- **Rationale**: Dots never appear in collection slugs or tokens, so `reply.` addresses cannot collide with collection addresses. The HMAC makes the address unforgeable without storing it, matching the spec's "not separately stored" rule. The address is a function of the thread only, so it is the same for every recipient (FR-023).
- **Alternatives considered**: Storing a reply token per thread. Rejected by the spec's entity definition and it adds a table with no benefit.

## Collection address lifecycle

- **Decision**: Turning on creates one active `CollectionEmailAddress`. Regenerating and turning off soft-delete the active row (`deletedAt`) inside a transaction, and regenerate creates the new row in the same transaction. Routing only matches rows with `deletedAt IS NULL`. A partial unique index enforces one active row per collection.
- **Rationale**: Gives FR-002/FR-003 without any window where both old and new tokens work. Soft delete keeps the audit trail for the delivery log.
- **Token**: 10 characters drawn from `a-z0-9` using `crypto.randomInt` (not `Math.random`), with a unique index on `token`. A collision retries the insert.

## Attribution and author rules

- **Decision**: The author of a new page or appended section is the sender when the sender can create documents in the collection (or append a section, which needs `read` on the target). Otherwise the author is the address owner (the manager who turned email on), and the page header reads "Sent by <sender> via email". If the owner is no longer an active manager of the collection, the author falls back to an active workspace admin (spec Assumptions, FR-018).
- **Rationale**: Matches FR-017 and FR-018 exactly and keeps the page creator a real person with permissions.

- **Decision**: The "Sent by" header is derived from the `InboundMessage` row whose outcome is Filed (or Added to page) for the document. No new `Document` column is added.
- **Rationale**: The message record already holds sender, message id and document link (Key Entities, Email Attribution on a Page). Avoids a migration on the hot `documents` table.

## Appending to an existing page

- **Decision**: Appends run in a transaction that loads the document with `LOCK.NO_KEY_UPDATE` (`lock.of` set to `Document` when scopes add joins), reads the persisted Y.js state, appends the converted nodes at the end, and writes the state back with `DocumentHelper.applyToState`. The trailing paragraph is normalized with `withTrailingNode`.
- **Rationale**: Follows the AGENTS.md rules for server-side content replacement and row locks. The lock blocks a concurrent first-editor initialization from losing the append.
- **Alternatives considered**: Calling the public `documents.update` path as a user. Rejected: it would require edit permission, which FR-014 forbids.
- **Risk**: A live editor may hold unsaved changes. Mitigation: the collaboration server merges the persisted state on its next sync, which is the same path as other server-side edits. Verify in the implementation phase with a connected client.

## Original message storage and access

- **Decision**: The raw MIME is stored as a private file through `FileStorage` with a new attachment preset for email originals. It is never exposed by signed URL. Reads go through an authorized API route that checks `documents.read` on the linked document and streams the bytes.
- **Rationale**: The spec's "Original message access" assumption rejects the PRD's public upload preset because it conflicts with G3 and FR-009.
- **Alternatives considered**: Signed redirect URLs with a short expiry. Rejected: a link forwarded out of Outline still works until expiry, and the spec wants readability limited to page readers.

## Deletion

- **Decision**: Soft deleting a page keeps its original message (so restore works). Permanent deletion of the page deletes the original attachment file and its `InboundMessage` rows' stored original reference, through the existing permanent-delete command.
- **Rationale**: FR-041 says "deleting", and the spec's Edge Cases use the trash lifecycle. Deleting at permanent delete keeps restore working.
- **Alternatives considered**: Delete at soft delete. Rejected: it makes restore lose the original, which breaks the trash model.
- **Open point**: If the product owner wants deletion at the trash step, change only this decision.

## Retries and idempotency

- **Decision**: Dedupe key is SHA-256 of the raw MIME bytes plus the recipient address, enforced by a unique index. A redelivery produces the same key and is ignored after the first success (FR-031).
- **Rationale**: Works for SES and Mailgun without trusting provider message ids, which can differ between retries.

- **Decision**: The queued task uses `attempts: 4` (one initial try and three retries) with exponential backoff, matching "retried up to three times" in FR-032. Permanent outcomes (Unknown sender, No access, Address turned off, Empty reply) are recorded directly and never thrown, so they are not retried.
- **Rationale**: Only transient failures (S3 read, provider download, database) are worth retrying.

## Feature gating

- **Decision**: Three gates, all must pass:
  1. **Deployment**: `INBOUND_EMAIL_PROVIDER` is set and its credentials and `INBOUND_EMAIL_DOMAIN` are configured. Without them the feature is unavailable (FR-040).
  2. **Cloud rollout**: on cloud, the team must have the `emailToOutline` team flag (an Outline-managed value, not user-visible, added to `TeamFlag`). Self-hosted skips this gate (FR-039).
  3. **Workspace setting**: `TeamPreference.EmailToOutline`, default on, toggled by admins under Settings → Features (FR-038).
- **Rationale**: Matches the spec's three separate controls: operator, Outline rollout, and workspace admin.

## Notification threading

- **Decision**: Comment notification emails add a `replyTo` header through the existing `BaseEmail.replyTo` hook, and nothing else changes. Message-id and references come from the existing `Notification.emailMessageId` and `emailReferences`.
- **Rationale**: FR-026 requires identical threading headers. The hook exists already.

## Confirmations and loop prevention

- **Decision**: Confirmations are a new `BaseEmail` template sent through the existing `EmailTask`. They carry `Auto-Submitted: auto-replied` and `X-Outline-Email: confirmation`. Inbound processing drops any message with `Auto-Submitted` other than `no`, a `Precedence` of `bulk`, `junk` or `list`, or the Outline confirmation marker.
- **Rationale**: Prevents loops (FR-034). `Mailer.sendMail` needs an optional `headers` field, which is an addition to the mailer.

## Logging and metrics

- **Decision**: Events for address changes and email-created pages, appends and comments use the existing `Event` model with `data.source = "email"` and `data.inboundMessageId`.
- **Rationale**: Spec Assumptions, "Metrics" says to follow the existing event model.

## Rate limits

- **Decision**: Regenerate and turn-on/off routes use `rateLimiter` middleware. The inbound webhook is rate limited by source only in the sense of the provider's own limits, not by the app, because a burst of legitimate mail must not be dropped.
- **Rationale**: Protects sensitive endpoints while keeping provider delivery reliable (FR-042).
