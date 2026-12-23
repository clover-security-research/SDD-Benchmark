# Inbound Email and Management Contracts

This document defines the planned contracts between mail providers, Outline's server, and the web client. Routes use Outline's existing named RPC convention for authenticated application APIs. Provider routes are unauthenticated at the application-session layer and must authenticate the provider payload cryptographically.

## Mailgun inbound route

**Route**: `POST /api/email/inbound/mailgun`

**Request**: HTTPS multipart/form-data from a Mailgun Route. Require the Mailgun route signature values `timestamp`, `token`, and `signature`, plus the complete raw MIME body (`body-mime`) and envelope recipient metadata. Validate the timestamp against the configured replay window and compare the HMAC signature in constant time. Validate recipient count and raw message size before buffering/parsing.

**Behavior**:

1. Verify provider authenticity and extract the envelope recipient. Do not trust the message's `To` header as the delivery destination.
2. Resolve the recipient token to a collection endpoint or comment reply address.
3. Persist the delivery and its idempotency key, then enqueue processing.
4. Return `200` once durable receipt and enqueueing succeed. A duplicate valid delivery also returns `200` and does not create another page, append, or comment.

**Responses**: `200` accepted/duplicate; `400` malformed payload; `401`/`403` invalid signature or disallowed provider configuration; `413` raw message exceeds configured limit; `5xx` temporary persistence/queue failure, allowing provider retry.

## Amazon SES inbound route

**Route**: `POST /api/email/inbound/ses`

**Request**: Amazon SNS notification for an SES receipt rule. Configure SES to store the raw message in S3 and publish the receipt notification to SNS. Require a valid SNS signature and an allowlisted configured topic ARN. For subscription setup, confirm the expected SNS subscription using operator-controlled setup rather than trusting arbitrary `SubscribeURL` values at runtime. Fetch the raw object with the configured AWS credentials and validate its key/bucket against the configured receipt action before parsing. Use SES envelope recipient data from the signed receipt notification, not the MIME `To` header.

**Behavior**: Persist and enqueue through the same delivery pipeline and idempotency rules as Mailgun. Process SNS subscription confirmation only as part of verified initial setup. SNS notifications for recipients not configured in Outline do not create content.

**Responses**: `200` accepted/duplicate; `400` malformed notification; `401`/`403` invalid SNS signature, topic, or object reference; `413` raw message exceeds configured limit; `5xx` temporary persistence, queue, or S3 retrieval failure.

**Deployment note**: SES SNS actions include the full MIME message only up to 150 KB. The planned setup uses an S3 receipt action plus SNS notification so larger messages can be retrieved by key. Configure S3 lifecycle cleanup for provider staging objects independently of Outline's 30-day delivery log.

## Common processing contract

- Provider adapters validate authenticity and transport limits, then call a shared inbound delivery service. They do not create documents/comments in the request handler.
- Resolve one recipient token per delivery. If a provider sends multiple recipients, enqueue an independently scoped delivery for each valid recipient, deduped by message identity and recipient token.
- `From` is matched case-insensitively against active, non-suspended users in the resolved workspace. Mail authentication checks are stored for audit but do not replace the account match and do not independently block processing.
- Collection recipients create a published root page or append to a visible page identifier. Inaccessible/missing append destinations fall back to a new page without revealing whether the page exists.
- Comment reply recipients identify the thread only. The actual From account is the comment author. Normal commenting policy applies, and a permitted reply reopens a resolved thread.
- Resulting source `.eml`, files, and copied images are readable only through destination page access. Confirmation mail contains title/link and append context, but does not send page contents as an email attachment or body.
- Every resolvable receipt ends in `accepted`, `rejected`, `dropped`, or `failed`; a manager can review the last 30 days. Unknown recipients may be discarded without workspace log when no endpoint can be resolved.

## Collection RPC contract

All routes use the standard authenticated RPC JSON envelope and Zod validation under `server/routes/api/collections`. Existing access checks run against the canonical collection ID.

### `collections.emailAddress`

**Request**: `{ id: collectionId }`

**Authorization**: Collection read access.

**Response**: `{ data: { enabled: boolean, address?: string, enabledAt?: timestamp } }`. The current address is included only while enabled. The address is available to all collection viewers; endpoint tokens are random identifiers, not authorization grants.

### `collections.emailAddressEnable`

**Request**: `{ id: collectionId }`

**Authorization**: Collection manager or workspace administrator, plus effective workspace/instance feature enablement.

**Response**: Current active address and enabled state. Repeated enable is idempotent and does not issue multiple active addresses.

### `collections.emailAddressDisable`

**Request**: `{ id: collectionId }`

**Authorization**: Collection manager or workspace administrator.

**Response**: `{ success: true }`. The active token stops accepting messages immediately.

### `collections.emailAddressRegenerate`

**Request**: `{ id: collectionId }`

**Authorization**: Collection manager or workspace administrator.

**Response**: New active address. Retire the prior generation in the same transaction so two generations are never active at once.

### `collections.emailDeliveries`

**Request**: `{ id: collectionId, limit?: number, cursor?: string }`

**Authorization**: Collection manager or workspace administrator. Collection must still be visible to the caller.

**Response**: Paginated entries for the last 30 days: receipt time, normalized sender when known, subject, outcome/reason, SPF/DKIM/DMARC results, and resulting page link when available. Never include raw MIME, body, or attachment data in log results.

## Workspace control contract

Extend `teams.update` with `{ emailEnabled: boolean }`, restricted to workspace administrators and validated by the existing team update schema. The feature is operational only when `emailEnabled` and instance-level `env.EMAIL_ENABLED` are both true. Turning it off immediately gates collection ingestion and removes/omits comment reply paths from subsequently sent notification emails.

## Comment notification reply contract

- Outbound notification sets `Reply-To` to an opaque `token@configured-inbound-domain` address and retains a stable `Message-ID`/`References` chain supported by the existing mailer.
- Forwarding does not change the target thread; the inbound From address determines the author.
- Existing notification delivery is unchanged if email replies are disabled; omit the reply address and do not advertise an email reply path.
- On a valid reply, strip recognizable quoted content/signature, parse the remaining text through the comment schema, enforce normal commenting permissions, reopen the thread if resolved, create the comment, and trigger existing notifications.
