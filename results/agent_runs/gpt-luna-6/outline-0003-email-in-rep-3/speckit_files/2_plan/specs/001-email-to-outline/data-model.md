# Data Model: Email to Outline

## CollectionEmailAddress

Represents one address generation for a collection. The active generation accepts mail; disabled and replaced generations remain recognizable for delivery outcomes but never accept processing.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required; must match the collection workspace. |
| `collectionId` | UUID | Required foreign key to `collections`. |
| `tokenHash` | string | Required; keyed hash of a cryptographically random local-part token; unique and used for inbound lookup. |
| `tokenEncrypted` | encrypted string or null | Required while active; encrypted with the existing `SECRET_KEY`-backed model encryption and cleared when disabled/replaced. |
| `state` | enum | `active`, `disabled`, or `replaced`. |
| `enabledById` | UUID | Required user who enabled this generation; used as page creator for email-created pages. |
| `createdAt` | timestamp | Address generation time. |
| `disabledAt` | timestamp or null | Set on disable or replacement. |
| `replacedById` | UUID or null | New generation when rotated. |

**Relationships and constraints**: Belongs to one collection and workspace; belongs to the enabling user. A partial unique index permits at most one `active` address generation per collection. `tokenHash` is globally unique. `teamId` and `collectionId` must agree. A transaction changes the previous active row to `replaced` before creating/activating a new generation, making the old address invalid immediately.

**Validation**: Token is at least 256 random bits, encoded for an email local part; inbound domain comes from instance configuration. An addressed append uses `token+<uuid-or-full-slug>@domain`. Enable/disable/rotate requires collection manager or workspace administrator ability. A viewer can read only the decrypted active address value, never the hash or inactive token. Reuse the repository's `Encrypted` model decorator and clear ciphertext on state transition away from active.

**States**: `active -> disabled`; `active -> replaced`; disabled/replaced generations are terminal and are only used to associate a rejection outcome with the collection.

## InboundEmailDelivery

Time-limited, manager-visible record of one collection-address delivery attempt. The record does not contain message body, MIME, attachment bytes, or a raw provider payload.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required workspace relation. |
| `collectionId` | UUID | Nullable if the address cannot be resolved; otherwise the associated collection. |
| `collectionEmailAddressId` | UUID | Nullable if no generation can be identified. |
| `provider` | enum | `ses` or `mailgun`. |
| `providerMessageId` | string | Required normalized idempotency key: SES message ID or Mailgun SHA-256 of raw MIME plus envelope recipient. |
| `senderEmail` | string | Parsed From address, normalized for case-insensitive account matching. |
| `subject` | string | Sanitized and length-limited for the history list. |
| `receivedAt` | timestamp | Provider receive time when trusted, otherwise webhook receive time. |
| `state` | enum | `queued`, `processing`, `filed`, `appended`, `unknown_sender`, `disabled_address`, `feature_disabled`, or `failed`. |
| `authenticationResults` | JSON object or null | Normalized SPF/DKIM/DMARC provider verdicts; display only and never an acceptance gate. |
| `failureCode` | string or null | Safe, non-content-bearing error category for the manager UI. |
| `documentId` | UUID or null | Resulting page, if any. |
| `commentId` | UUID or null | Resulting comment reply, if applicable. |
| `createdAt` / `updatedAt` | timestamp | Queue and processing lifecycle. |
| `expiresAt` | timestamp | Set to 30 days after receipt for delivery history cleanup. |

**Relationships and constraints**: Belongs to a workspace, optionally collection and address generation, and optionally resulting document/comment. Index `(collectionId, receivedAt DESC)` for history and `(provider, providerMessageId)` for retry detection while the history entry is retained. Successful page and comment content have their own durable idempotency relation so retry protection remains after this history row expires.

**Validation and access**: Only collection managers and workspace admins can list entries. Present only time, sender, subject, outcome, authentication verdicts, failure category, and an authorized result link. Do not expose provider payload, full headers, body text, or raw MIME in this presenter. Keep entries for 30 days and delete through a scheduled cleanup task.

**States**: `queued -> processing -> filed | appended | unknown_sender | disabled_address | feature_disabled | failed`. Retryable worker errors remain retryable and do not transition to terminal `failed` until retry policy is exhausted.

## DocumentEmailSource

Durable source information for a successfully filed or appended message. It makes original MIME available under the same access rules as the related document.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | UUID | Primary key. |
| `documentId` | UUID | Required document relation; canonical document ID. |
| `attachmentId` | UUID | Required private attachment storing original RFC822/MIME. |
| `provider` | enum | `ses` or `mailgun`. |
| `providerMessageId` | string | Required normalized identifier used for deduplication: SES message ID or Mailgun raw-MIME/recipient fingerprint. |
| `senderUserId` | UUID | Matched active workspace user. |
| `senderEmail` | string | From address at receipt, retained for attribution. |
| `subject` | string | Original subject, including `Re:`/`Fwd:` prefixes. |
| `messageDate` | timestamp | Parsed message date, with trusted receive time as fallback. |
| `operation` | enum | `created` or `appended`. |
| `createdAt` | timestamp | Processing completion time. |

**Relationships and constraints**: Belongs to one document and one private attachment; the attachment follows the configured object storage backend. Unique `(provider, providerMessageId)` prevents repeat file/append while the related content exists. A document can have many source messages. The original is retained for the lifetime of the related document; delivery-history expiry does not remove it.

**Validation and access**: Read endpoint first loads the source, then authorizes `read` on the linked document before streaming/rendering the original. Creating a source is part of the inbound command's transaction after files are stored; if database persistence fails, remove the unreferenced object. The document's interactive creator remains the collection address enabler per FR-012; actual sender is retained here and in activity data as “sent by email.”

## CommentEmailReplyToken

Maps an opaque Reply-To local part to one root comment thread.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required workspace relation. |
| `rootCommentId` | UUID | Required root comment relation; unique. |
| `tokenHash` | string | Required keyed hash of random opaque token; unique. |
| `tokenEncrypted` | encrypted string or null | Required while active to construct notification Reply-To; clear when revoked. |
| `createdAt` | timestamp | Token creation time. |
| `revokedAt` | timestamp or null | Set when the root thread/document is deleted or reply capability is revoked. |

**Validation and access**: Include the decrypted reply address in comment notification `Reply-To` only while Email to Outline and provider configuration are enabled. Token possession identifies a thread but grants no permission: processing still requires an active From-address match in the same workspace and current comment permission on the document. Never include comment/document IDs in the address. Reuse the existing `Encrypted` model decorator for ciphertext and clear it when revoked.

## CommentEmailSource

Durable idempotency and attribution relation for a comment created from email.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | UUID | Primary key. |
| `commentId` | UUID | Required created comment. |
| `teamId` | UUID | Required workspace. |
| `provider` | enum | `ses` or `mailgun`. |
| `providerMessageId` | string | Required normalized identifier; unique with provider (SES message ID or Mailgun raw-MIME/recipient fingerprint). |
| `senderUserId` | UUID | Matched active workspace user and comment author. |
| `receivedAt` | timestamp | Message receive time. |

**Relationships and constraints**: One relation per email-created comment; unique `(provider, providerMessageId)`. This durable key prevents a retry from creating a second comment after the 30-day collection history expires. The comment follows existing document/thread permission and notification behavior.

## Workspace feature setting and activity attribution

Add an `emailToOutline` boolean to `TeamPreference` and `TeamPreferences`, defaulting to disabled unless the installation has inbound provider/domain configuration. Only workspace administrators may change it. Inbound route processing checks this preference, collection address state, and active configuration immediately before side effects.

Use existing document activity/change mechanisms with an email source marker and actual sender identity. For email-created pages, keep `Document.createdById` set to the address enabler while rendering email attribution from the source relation. Append revisions and activities identify the matched sender and email operation without changing page sharing settings.
