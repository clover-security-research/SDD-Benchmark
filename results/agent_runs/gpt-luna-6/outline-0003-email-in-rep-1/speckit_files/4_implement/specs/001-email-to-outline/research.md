# Research: Email to Outline

## Decisions

### Use provider adapters and one normalized inbound-message pipeline

**Decision**: Implement separate SES and Mailgun ingress adapters that verify provider authentication, extract the SMTP envelope recipient and sender, then map metadata and MIME content into a shared inbound-message representation. Persist each collection-address delivery before acknowledging the provider, then enqueue processing by delivery ID. Treat a repeated provider notification or Message-ID as the same delivery.

**Rationale**: The provider request formats and verification mechanisms differ, while page creation, authorization, deduplication, history, and retry behavior should be shared. The SMTP envelope recipient is authoritative for address routing; message To/Cc headers may not match the actual recipient. A persisted row supports idempotency and recovery if Redis scheduling fails after database commit.

**Alternatives considered**: Separate end-to-end processors per provider would duplicate authorization and content behavior. Synchronously processing message content in the webhook would increase provider timeouts and memory use and make retries less controlled.

**Sources**: Repository route mounting and raw body support are in server/routes/api/index.ts and server/middlewares/validateWebhook.ts. Provider documentation: [SES receiving concepts](https://docs.aws.amazon.com/ses/latest/dg/receiving-email-concepts.html), [Mailgun inbound HTTP format](https://documentation.mailgun.com/docs/mailgun/user-manual/receive-forward-store/receive-http).

### Receive SES content through S3 and SNS

**Decision**: Configure SES receipt rules to save raw MIME to S3 and publish an SNS notification with the S3 object reference. Verify SNS signatures and the configured topic before reading the object. Remove temporary raw objects after processing or apply a short S3 lifecycle expiration.

**Rationale**: SES SNS notifications only contain the full MIME payload up to 150 KB; the S3 action supports larger messages (up to the documented 40 MB receiving limit). This covers attachments without relying on inline notification bodies. Use receipt.recipients rather than MIME To/Cc to route the local part and optional page suffix.

**Alternatives considered**: Inline SNS content is too small for common attachments. Lambda-only receipt events expose useful headers and verdicts but do not supply the full message body. Storing originals in the application database would add unnecessary blob storage.

**Sources**: [SES email receiving concepts](https://docs.aws.amazon.com/ses/latest/dg/receiving-email-concepts.html), [SES S3 receipt action](https://docs.aws.amazon.com/ses/latest/dg/receiving-email-action-s3.html), [SES quotas](https://docs.aws.amazon.com/ses/latest/dg/quotas.html), [SNS signature verification](https://docs.aws.amazon.com/sns/latest/dg/sns-verify-signature-of-message.html).

### Verify Mailgun signatures and bound route requests

**Decision**: Use a Mailgun inbound route that posts to a dedicated webhook. Verify the route signature using HMAC-SHA256 over timestamp plus token and the configured Mailgun webhook signing key, compare signatures in constant time, reject stale/replayed tokens, and enforce multipart/form limits while consuming the request. Extract SPF/DKIM/DMARC values as informational results.

**Rationale**: A signed request prevents arbitrary callers from injecting mail. Streaming limits prevent oversized multipart messages from exhausting memory. Mailgun retries temporary failures, so duplicate request delivery must be safe.

**Alternatives considered**: Trusting source IP addresses alone is brittle and does not authenticate each request. Parsing an unlimited body before checking its signature permits resource exhaustion.

**Sources**: [Mailgun webhook security](https://documentation.mailgun.com/docs/mailgun/user-manual/webhooks/securing-webhooks), [Mailgun inbound route format](https://documentation.mailgun.com/docs/mailgun/user-manual/receive-forward-store/receive-http), [Mailgun retries](https://documentation.mailgun.com/docs/mailgun/user-manual/webhooks/webhook-retries).

### Use mailparser and Outline's existing document conversion path

**Decision**: Parse raw MIME with the already-installed mailparser dependency. Prefer HTML body and fall back to plain text; pass HTML through DocumentConverter.htmlToProsemirror and preprocess plain text as text, never as trusted markup. Resolve inline CID images, attach supported files within the workspace limit, and store a private original .eml attachment linked from the resulting page.

**Rationale**: DocumentConverter.htmlToProsemirror removes unsafe/non-content HTML and runs Outline's HTML preprocessor and schema parser. attachmentCreator and existing storage helpers preserve attachment metadata and stable URLs. The original message stays with the page rather than in short-lived delivery history.

**Alternatives considered**: Reimplementing HTML-to-ProseMirror conversion would diverge from imports and editor behavior. Storing only parsed body content would fail the original-message retention requirement.

**Sources**: server/converters/DocumentConverter.ts, server/converters/HtmlPreprocessor.ts, server/commands/attachmentCreator.ts, server/models/helpers/ProsemirrorHelper.tsx, server/models/helpers/AttachmentHelper.ts.

### Scope email-origin attachments to the resulting document

**Decision**: Associate email-origin attachments with the resulting document, mark them as document-scoped, and enforce document-read authorization when redirecting them. Keep the existing workspace-wide behavior for unrelated private attachments unchanged.

**Rationale**: The current attachment redirect explicitly grants private attachment access to any member of the workspace. Storing email content with the existing private flag alone would not satisfy the requirement that originals, attachments, and images remain available only to readers of the resulting page.

**Alternatives considered**: Relying on an unguessable attachment UUID or on the attachment URL appearing only inside page content does not enforce the stated ACL. Changing all private attachment redirects to document-level checks would change existing attachment semantics.

**Sources**: server/routes/api/attachments/attachments.ts, server/models/Attachment.ts, server/models/helpers/AttachmentHelper.ts.

### Use context-aware document creation and serialized append operations

**Decision**: Create pages through the document command/model path as published top-level documents in the addressed collection. Append a dated section to an existing page using ProseMirror fragments, update markdown and collaborative Yjs state with DocumentHelper.applyToState, and hold a target-document row lock through the save. Resolve short IDs or full slugs to the canonical document ID before writes.

**Rationale**: Existing code handles revisions, change events, collaborative state, trailing nodes, and attachments. A row lock serializes concurrent append operations. Page lookup must be separate from write authorization because spec permits appending without target-page edit permission; the sender must still be able to read the addressed collection.

**Alternatives considered**: Writing document text or JSON directly could desynchronize collaborative state and bypass model events. Requiring target-page edit permission conflicts with the feature requirements.

**Sources**: server/commands/documentCreator.ts, server/models/helpers/DocumentHelper.tsx, server/models/Document.ts, server/models/helpers/ProsemirrorHelper.tsx.

### Separate content actor from email sender attribution where required

**Decision**: When the sender cannot create pages in the addressed collection, create the page under the collection address owner's account, while storing the authenticated envelope sender in explicit email-source metadata and the activity event. Render sender identity in the page header. For append operations, record the sender as the activity actor without changing page access or existing content.

**Rationale**: The spec requires both owner-backed page creation and visible sender attribution, including page history/activity. Reusing only createdById cannot represent both roles.

**Alternatives considered**: Always setting the actual sender as the document creator incorrectly implies create permission and conflicts with the required owner filing behavior. Attributing only to the owner hides who submitted the content.

**Sources**: server/commands/documentCreator.ts, server/models/Document.ts, existing context-backed model event patterns in server/context.ts.

### Reuse comment policy and notification threading with an opaque thread token

**Decision**: Add a reusable opaque reply token for each comment root. Include its address in supported comment notification Reply-To headers while preserving Notification.emailMessageId() and emailReferences(). For inbound replies, match the provider envelope sender case-insensitively to an active workspace user, recheck authorize(user, \"comment\", document), remove quoted text/signatures, explicitly reopen a resolved root, and create the reply through Comment.createWithCtx.

**Rationale**: The current notification system already creates stable RFC threading headers. A thread token identifies the target but does not bind the reply to the original recipient, allowing a forwarded notification to be answered by another eligible active account.

**Alternatives considered**: Putting a raw comment ID in Reply-To is enumerable and harder to revoke. Creating comments directly would bypass model events and subscriber notifications. The current normal reply path does not reopen resolved roots, so this behavior needs an explicit command step.

**Sources**: server/models/Notification.ts, server/emails/templates/BaseEmail.tsx, server/emails/mailer.tsx, server/routes/api/comments/comments.ts, server/models/Comment.ts, server/policies/document.ts.

### Keep address state, message history, and idempotency in PostgreSQL

**Decision**: Add a first-class collection address model retaining active, disabled, and replaced address records; a delivery model with provider IDs, normalized Message-ID, sender, subject, auth verdicts, attempts, outcome, target page or comment root; and a comment reply-token model. Add a unique key on target plus normalized Message-ID and a unique provider delivery identifier where available. Keep collection delivery history query-filtered by receivedAt to 30 days and add periodic cleanup.

**Rationale**: Database uniqueness handles concurrent provider retries for both collection messages and comment replies. Retaining retired address records permits disabled/replaced outcomes to appear in history. A query cutoff enforces product behavior even if cleanup runs late.

**Alternatives considered**: Redis-only deduplication expires and can lose history. A JSON field on Collection cannot efficiently store multiple historical addresses and message outcomes or enforce per-message uniqueness.

**Sources**: Existing Sequelize conventions in server/models/Collection.ts, server/models/WebhookDelivery.ts, server/queues/tasks/CleanupOldEventsTask.ts, and server/queues/tasks/index.ts.

### Use a deployment gate plus workspace administrator setting

**Decision**: Add deployment configuration for inbound domain/provider credentials and an environment-level kill switch. Add a persisted workspace/team setting that administrators can disable. Enable only when the deployment is configured and the workspace setting permits it. Cloud defaults on when the cloud ingress is provisioned; self-hosted installations remain off until configured and enabled.

**Rationale**: Workspace control and self-hosted setup are separate requirements. Provider credentials and domain configuration belong in environment secrets, while the admin toggle belongs with persisted Team settings.

**Alternatives considered**: One process environment flag cannot let a workspace admin switch off intake. A Team preference alone could advertise nonfunctional addresses when no provider route/domain is configured.

**Sources**: server/env.ts, server/models/Team.ts, server/routes/api/teams/schema.ts, server/routes/api/teams/teams.ts.

### Copy private-network images only through filtered fetch

**Decision**: Process image sources from the email body with the existing filtered fetch utility, enabling private IP access only for this image-copy path and limiting destinations to configured ALLOWED_PRIVATE_IP_ADDRESSES. Enforce a short timeout, redirect revalidation, content type checks, and streaming byte cap. Fail soft on blocked or invalid sources and retain the original external link where appropriate.

**Rationale**: The existing attachment helper intentionally skips internal URLs. Email content is untrusted, so disabling private-IP filtering globally would create SSRF risk. The repository already offers an administrator-controlled private IP/CIDR allowlist and request filtering agent.

**Alternatives considered**: Blocking every private image violates the private-network image requirement. Allowing all private destinations or using an unfiltered fetch would expose internal services and metadata endpoints.

**Sources**: server/utils/fetch.ts, server/utils/requestFilteringAgent.ts, server/env.ts, server/models/helpers/ProsemirrorHelper.tsx.

## Resolved Clarifications

- The envelope sender is the identity matched to an active account; the display From header is preserved as message metadata but is not used for authorization.
- SPF, DKIM, and DMARC results are shown in history and do not block processing.
- Message-ID deduplication is scoped to the addressed collection email address; provider delivery IDs additionally protect webhook retries.
- Retired addresses remain persisted but inactive so incoming messages can be classified as disabled/replaced.
- Delivery metadata expires after 30 days. The original message attachment remains available with the resulting page subject to that page's access.
- A missing append target falls back to new page creation. A found target is updated even if it is in another collection or the sender lacks edit permission, after checking access to the addressed collection.
- Inbound failures get up to three retries after the initial processing attempt, for at most four total attempts. Durable queued records are eligible for recovery if after-commit Bull enqueueing fails.
- Configuration names, provider endpoint paths, and RPC method names are specified as implementation contracts in the following artifacts; no external user clarification is outstanding.
