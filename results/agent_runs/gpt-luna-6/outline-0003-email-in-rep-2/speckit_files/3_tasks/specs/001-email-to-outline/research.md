# Research: Email to Outline

## Decisions

### Provider ingress

- **Decision**: Add provider-specific adapters behind dedicated inbound Koa routes. Mailgun sends a signed Routes callback; verify its timestamp, token, and signature before accepting the request. Amazon SES uses a receipt rule that stores the raw message in S3 and publishes an SNS notification; validate the SNS envelope/topic, then retrieve the raw message from S3 using the SES object reference. Resolve the destination using the verified envelope recipient. Return a success response only after recording the delivery and scheduling processing.
- **Rationale**: This supports both named providers and preserves the raw MIME source for large emails. SES SNS notifications can include the complete message only up to 150 KB, while SES can store messages up to 40 MB in S3; an S3-backed receipt rule avoids making the SNS payload-size limit the application's effective message limit. The actual accepted size remains bounded by an explicit application limit.
- **Alternatives considered**: A single unsigned generic webhook was rejected because it cannot establish provider authenticity. SES SNS-only raw payload handling was rejected because it excludes messages over the SNS limit. Polling a mailbox was rejected because it adds credentials and polling delay and is not the provider flow specified for self-hosting.
- **References**: [Mailgun webhook security](https://documentation.mailgun.com/docs/mailgun/user-manual/webhooks/securing-webhooks), [SES receiving email concepts](https://docs.aws.amazon.com/ses/latest/dg/receiving-email-concepts.html), [SES S3 receipt action](https://docs.aws.amazon.com/ses/latest/dg/receiving-email-action-s3.html), [SES SNS receipt action](https://docs.aws.amazon.com/ses/latest/dg/receiving-email-action-sns.html).

### MIME parsing and content conversion

- **Decision**: Reuse the installed `mailparser` package through the existing MIME conversion patterns. Prefer sanitized HTML when present and use the parsed plain-text alternative when HTML is absent. Convert into the existing ProseMirror document/comment schema; keep the original RFC 822 message as a private attachment associated with the destination content.
- **Rationale**: `server/converters/MimeArchiveConverter.ts` already uses `simpleParser`, supports HTML/plain-text fallback, and handles MIME inline parts. `server/converters/DocumentConverter.ts` converts HTML into the Outline schema. Reuse avoids parallel parsing/conversion behavior and new dependency management.
- **Alternatives considered**: Hand-written MIME parsing was rejected due to multipart, charset, and encoded-header complexity. Storing email bodies as raw HTML was rejected because content must use the editor schema and standard sanitization/serialization path.
- **Implementation constraints**: Enforce provider/request size limits before buffering and parsing. Normalize MIME inline image references to stored attachments. Sanitize untrusted links and HTML before conversion. Treat each attachment independently; skip oversize or invalid parts without failing the body. Keep original message and extracted files under the destination page's access rules.

### Identity, access, and attribution

- **Decision**: Resolve the From address case-insensitively to an active, non-suspended user in the workspace identified by the collection endpoint or comment thread. Check collection visibility for every collection delivery, and page visibility for append destinations. For a sender who can view but cannot create pages, use the endpoint enabler as the page creator while storing and rendering the actual sender separately. Use a trusted inbound command after explicit policy checks rather than weakening normal create/update/comment policies.
- **Rationale**: This satisfies guest/viewer capture and append-by-viewer requirements while preserving existing CanCan checks and avoiding permission grants. `User.findByEmail` is workspace-scoped, but processing must also ensure the user remains active and not suspended.
- **Alternatives considered**: Temporarily granting create/update permission or running normal API routes as the sender was rejected because it changes account privileges or fails for view-only users. Falling back to a normal edit by the address enabler was rejected because the sender must remain visible as the source.
- **Relevant code**: `server/models/User.ts`, `server/policies/collection.ts`, `server/policies/document.ts`, `server/commands/documentCreator.ts`, `server/commands/documentUpdater.ts`, `server/routes/api/comments/comments.ts`.

### Endpoint and delivery persistence

- **Decision**: Use dedicated endpoint and delivery models. Keep retired endpoint generations so rotated addresses stop accepting mail while old recipient tokens can still be classified where resolvable. Enforce one active endpoint per collection and global token uniqueness. Store a stable idempotency key using provider message identity plus the resolved endpoint/thread; fall back to a hash of raw bytes and destination when no provider ID exists. Keep delivery outcomes for 30 days and purge expired rows asynchronously.
- **Rationale**: Address state and auditable delivery state have separate lifecycles. A unique database constraint is necessary because providers retry and multiple workers may race. Delivery logs need indexed time/team/endpoint queries and retained auth-check results. The spec explicitly requires log access for managers and up to 30 days of history.
- **Alternatives considered**: Putting tokens and log fields directly on `Collection` was rejected because it cannot represent retired addresses or multiple deliveries cleanly. Redis-only idempotency was rejected because it cannot support durable delivery review and can expire before provider retries finish. Storing full raw MIME indefinitely in the log was rejected; the source message is retained only as destination content and provider staging objects should have bounded lifecycle.

### Queue processing and atomic content changes

- **Decision**: Persist a `received` delivery and enqueue it transactionally; transition it through `queued`, `processing`, and a terminal outcome. Process each delivery independently. Create new pages through the document creation domain logic; append a ProseMirror section while holding a target document row lock; create comments through the existing comment model/notification path. Use the existing revision/collaborative-state update mechanisms for document writes. Reopen a resolved comment in the same transaction as an authorized email reply.
- **Rationale**: The queue isolates slow parsing, S3 retrieval, attachment storage, linked-image fetches, and outbound confirmation from provider request time. A locked delivery claim and unique key prevent duplicated side effects. The established command/model paths preserve revisions, events, and notifications.
- **Alternatives considered**: Synchronous processing in the provider request was rejected due to variable attachment and remote-image latency. Direct SQL document-content writes were rejected because they bypass revision and collaborative document handling. A standalone comment insert was rejected because it could skip normal notifications and access rules.

### Attachments, linked images, and source email

- **Decision**: Create eligible file attachments with existing attachment creation/storage helpers and link them into the resulting document. Copy linked images only through the existing guarded fetch utilities, with time, size, redirect, MIME-type, and outbound allow-policy checks. Skip failures individually. Make the original `.eml` available as an attachment on the created page or the page receiving an appended section.
- **Rationale**: Existing attachment helpers enforce Outline storage and size conventions. `server/utils/fetch.ts` already supports the configured `ALLOWED_PRIVATE_IP_ADDRESSES` policy required for approved internal image hosts. Keeping source artifacts on the page preserves its access boundary.
- **Alternatives considered**: Unrestricted `fetch` was rejected because message HTML is untrusted and could cause server-side request forgery. Linking to transient provider URLs was rejected because they may expire and are not protected by page permissions. Failing the full message on an individual bad attachment was rejected by the specification.

### Comment reply threading and notifications

- **Decision**: Give comment notification emails an opaque reply address that identifies the workspace and thread without embedding user identity. Process replies through the same inbound identity/access pipeline. Preserve normal mail threading headers using the existing `Mailer` support for `replyTo`, `messageId`, and `references`; send comment-created notifications through existing tasks. Strip recognizable quoted text/signatures before comment parsing.
- **Rationale**: A per-thread token works when notifications are forwarded or delivered to a shared mailbox because the reply sender is resolved independently. Existing email templates already provide `replyTo` hooks and outbound message identifiers.
- **Alternatives considered**: Inferring the thread from the subject alone was rejected because subjects are mutable and non-unique. Including a recipient's user ID in the reply address was rejected because forwarded replies must be attributable to the actual matched sender.

### Workspace control and UI

- **Decision**: Add an explicit workspace email feature setting, gated by both that setting and the deployment's existing `env.EMAIL_ENABLED`. Extend collection presenter/model payloads with the enabled address for readers; offer state changes and delivery logs only to collection managers/workspace administrators. Add setup instructions for SES and Mailgun to an existing self-hosting document.
- **Rationale**: `env.EMAIL_ENABLED` indicates instance mail capability but is not a per-workspace feature policy. Existing collection RPC routes, presenters, policies, MobX models, and scenes are the established integration points.
- **Alternatives considered**: Reusing an unrelated `TeamPreference` was rejected because this is a capability/security control, not a notification preference. Exposing logs through the collection payload was rejected because viewers can discover the address but only managers may inspect message metadata.

## Repository Findings

- Outbound mail and threading support: `server/emails/mailer.tsx`, `server/emails/templates/BaseEmail.tsx`, `server/emails/templates/CommentCreatedEmail.tsx`.
- Existing MIME parser and fixtures: `server/converters/MimeArchiveConverter.ts`, `server/test/fixtures/email-with-image.eml`, and `server/test/fixtures/email-plain-text.eml`.
- Existing named RPC routes and validation: `server/routes/api/collections/collections.ts`, `server/routes/api/collections/schema.ts`, and `server/routes/api/teams/teams.ts`.
- Existing document/comment/attachment operations: `server/commands/documentCreator.ts`, `server/commands/documentUpdater.ts`, `server/routes/api/comments/comments.ts`, `server/commands/attachmentCreator.ts`, and `server/models/helpers/AttachmentHelper.ts`.
- Existing task queue and delivery patterns: `server/queues/tasks/EmailTask.ts`, `server/queues/tasks/base/BaseTask.ts`, and `server/models/WebhookDelivery.ts`.
- Existing collection UI: `app/scenes/Collection/CollectionMeta.tsx`, `app/scenes/Collection/Actions.tsx`, `app/models/Collection.ts`, and `app/stores/CollectionsStore.ts`.
- Existing team settings UI: `app/scenes/Settings/Details.tsx`, `app/models/Team.ts`, `server/commands/teamUpdater.ts`, and `server/presenters/team.ts`.
