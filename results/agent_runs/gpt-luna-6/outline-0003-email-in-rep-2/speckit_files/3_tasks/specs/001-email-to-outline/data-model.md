# Data Model: Email to Outline

## CollectionEmailAddress

One persisted row represents one generation of an address for a collection. Keep retired generations so messages sent to an old address can be classified as retired when the destination token is still known.

| Field | Type | Rules and purpose |
|---|---|---|
| `id` | UUID | Primary key. |
| `teamId` | UUID | Workspace scope; indexed with endpoint state. |
| `collectionId` | UUID | Owning collection; foreign key, indexed. |
| `addressToken` | string | Cryptographically random opaque local-part token; globally unique. Combined with the configured inbound domain to form the address. |
| `enabled` | boolean | Whether this generation accepts new messages. |
| `enabledById` | UUID | User who enabled this generation; used for fallback page creator attribution. |
| `enabledAt` | timestamp | Creation/enable time. |
| `disabledAt` | timestamp nullable | Set on disable or regeneration. |
| `createdAt`, `updatedAt` | timestamps | Standard model timestamps. |

**Constraints and indexes**: unique `addressToken`; foreign keys to workspace, collection, and enabler; partial unique index on `collectionId` where `enabled = true`. Enabling creates the first generation; regenerating disables the current generation and creates a new token in one transaction. Disabling retires the current generation immediately. Validate that the collection belongs to `teamId` and is active before enabling.

## EmailReplyAddress

An opaque route from a comment notification reply address to a comment thread. It separates thread identification from the recipient and supports replies forwarded to a different active workspace user.

| Field | Type | Rules and purpose |
|---|---|---|
| `id` | UUID | Primary key. |
| `teamId` | UUID | Workspace scope. |
| `threadId` | UUID | Root comment/thread identifier; foreign key. |
| `addressToken` | string | Cryptographically random opaque token; globally unique. |
| `enabled` | boolean | Must be false when the workspace feature is disabled or the thread is no longer replyable. |
| `createdAt`, `updatedAt` | timestamps | Standard model timestamps. |

**Constraints and indexes**: unique token; index by `teamId, threadId`; foreign keys to team and root comment. A reply address identifies only a thread, never a user. The sender is resolved from the reply's From address.

## InboundEmailDelivery

Durable receipt, processing/idempotency state, and delivery-log record for either a collection message or a comment reply.

| Field | Type | Rules and purpose |
|---|---|---|
| `id` | UUID | Primary key. |
| `teamId` | UUID nullable | Set when the endpoint/thread or active sender resolves a workspace; nullable for unresolvable input. |
| `collectionEmailAddressId` | UUID nullable | Resolved collection endpoint generation. |
| `emailReplyAddressId` | UUID nullable | Resolved comment reply route. Exactly one target route is set for processable deliveries. |
| `provider` | enum | `mailgun` or `ses`. |
| `providerMessageId` | string nullable | Provider or RFC 822 message identifier when present. |
| `idempotencyKey` | string | Hash/key built from provider identity plus resolved recipient route; fallback is raw-message digest plus route. Unique constraint prevents duplicate side effects. |
| `senderEmail` | string nullable | Parsed From address, normalized for matching and displayed in manager logs. |
| `subject` | string nullable | Parsed subject, safely encoded in UI. |
| `receivedAt` | timestamp | Provider receipt time when trusted, otherwise server receipt time. |
| `mailChecks` | JSON | Reported SPF, DKIM, and DMARC results; informational only. |
| `status` | enum | `received`, `queued`, `processing`, `accepted`, `rejected`, `dropped`, or `failed`. Terminal status must not be overwritten by late task callbacks. |
| `outcome` | string/enum nullable | Safe reason such as unknown sender, disabled address, inaccessible page fallback, permission rejection, oversize input, malformed message, or processing failure. |
| `senderUserId` | UUID nullable | Matched active user in the endpoint/thread workspace. |
| `documentId` | UUID nullable | Created page or append target. |
| `commentId` | UUID nullable | Comment created from a reply. |
| `processedAt` | timestamp nullable | Time terminal outcome was recorded. |
| `expiresAt` | timestamp | Set to 30 days after receipt; cleanup removes expired delivery rows. |
| `createdAt`, `updatedAt` | timestamps | Standard model timestamps. |

**Constraints and indexes**: unique `idempotencyKey`; indexes on `teamId, receivedAt`, `collectionEmailAddressId, receivedAt`, and `expiresAt`; foreign keys use nullification or retention-safe delete behavior so delivery history does not block content cleanup. Do not store full message bodies in the delivery log. The page attachment stores the original message under the destination content's ACL.

## Team email capability

Add a non-null boolean field such as `emailEnabled`, default false, to `Team`. It is a workspace-admin-controlled feature gate. Effective enablement requires both `Team.emailEnabled` and the instance-level `env.EMAIL_ENABLED`. When disabled, collection routes stop accepting content and comment notifications omit or disable reply addresses. Existing endpoint generations may remain stored but do not accept messages.

## Existing entities reused

- **User**: Matched case-insensitively by From address in the endpoint/thread workspace. Must be active and not suspended at processing time.
- **Collection / Document**: Collection email creates a root-level published document, or appends to a visible page. Existing collection/document access remains authoritative.
- **Attachment**: Stores eligible inbound files, copied images, and original `.eml` content. Attachment ACL is inherited through the destination page/document association.
- **Comment**: Stores the parsed reply and matched user's identity; existing comment notification tasks continue to notify the thread.

## Validation and transitions

```text
received -> queued -> processing -> accepted
                              ├──> rejected
                              ├──> dropped
                              └──> failed
```

- Only one worker may claim a non-terminal delivery at a time. Repeated provider callbacks with the same idempotency key return the prior outcome and do not enqueue duplicate content mutations.
- `accepted`, `rejected`, `dropped`, and `failed` are terminal. Late failures must not overwrite an accepted result.
- Unknown senders are dropped/rejected before any document, append, or comment mutation. SPF/DKIM/DMARC failure alone does not affect the transition.
- Oversize attachments are omitted independently. Oversize raw messages are rejected before MIME parsing. Failed linked-image retrieval does not fail otherwise eligible content.
- Page append is serialized under a document row lock and saves through the existing document/revision/collaboration path. Comment creation and thread reopening happen transactionally after the normal comment policy check.
- Expiry cleanup removes delivery outcomes after 30 days. Address endpoint and reply-route records remain for as long as needed to reject retired addresses and safely resolve existing notifications; cleanup must not reactivate retired tokens.
