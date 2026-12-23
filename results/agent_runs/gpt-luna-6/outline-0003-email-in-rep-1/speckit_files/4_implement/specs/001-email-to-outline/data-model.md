# Data Model: Email to Outline

## CollectionEmailAddress

One address record for a collection routing token. Keep retired rows so late messages to replaced or disabled addresses can be identified and reported.

| Field | Type | Rules |
|---|---|---|
| id | UUID | Primary key |
| teamId | UUID | Required; owning workspace |
| collectionId | UUID | Required; collection that receives the message |
| ownerId | UUID | Required; account used to create pages when the sender cannot create in the collection |
| localPart | string | Required, generated with cryptographic randomness, globally unique, normalized lowercase |
| status | enum | active, replaced, or disabled |
| replacedById | UUID nullable | New active address when this address was rotated |
| createdAt | timestamp | Address issuance time |
| updatedAt | timestamp | Last state change |
| disabledAt | timestamp nullable | Set when disabled or replaced |

Relationships: belongs to Team, Collection, and owner User; has many EmailDelivery rows. At most one active address per collection, enforced in application logic and with a partial unique index. Replacing the address deactivates the prior row and creates a new token within one transaction. The inbox domain is deployment configuration and is not stored per row.

Validation: collection manager permission is required to issue, replace, or disable. A reader may see an active address only after collection read authorization. Disabled and replaced addresses are never routable to content processing.

## EmailDelivery

Durable state for one message delivered to one collection address or comment reply token. Also acts as the unit of idempotency and background processing. Collection history only lists rows associated with a collection address.

| Field | Type | Rules |
|---|---|---|
| id | UUID | Primary key and queue payload |
| teamId | UUID | Required |
| targetType | enum | collection or comment |
| collectionId | UUID nullable | Required for collection-address deliveries; null for comment replies |
| collectionEmailAddressId | UUID nullable | Address row, including retired rows where known |
| commentRootId | UUID nullable | Root comment when the recipient is a comment reply token |
| provider | enum | ses or mailgun |
| providerDeliveryId | string nullable | Provider webhook/event identifier; unique with provider when present |
| messageId | string nullable | Normalized RFC Message-ID |
| senderEmail | string nullable | Normalized SMTP envelope sender |
| headerFrom | string nullable | Parsed display From retained for presentation only |
| subject | string | Decoded subject, bounded to a safe maximum |
| receivedAt | timestamp | Provider receive time when trusted; otherwise server receive time |
| authenticationResults | JSONB | SPF, DKIM, and DMARC verdicts; informational only |
| status | enum | queued, processing, filed, appended, comment_replied, unknown_sender, unauthorized_sender, disabled_address, or failed |
| attemptCount | integer | Retry count, starts at 0; capped at 3 retries after the initial attempt |
| outcomeDetail | string nullable | Safe user-facing reason; no raw MIME or secrets |
| documentId | UUID nullable | Resulting page for filed/appended outcomes |
| originalAttachmentId | UUID nullable | Private original-message attachment linked to a resulting page |
| processedAt | timestamp nullable | Terminal processing time |
| createdAt | timestamp | Row creation time |
| updatedAt | timestamp | State transition time |

Relationships: belongs to Team and exactly one target: CollectionEmailAddress (with its Collection) or comment root. It may reference a resulting Document and original Attachment. Add partial unique indexes for (collectionEmailAddressId, messageId) or (commentRootId, messageId) when Message-ID is present, and matching providerDeliveryId indexes scoped to the target. Collection history always applies receivedAt >= now - 30 days, independently of cleanup. Messages to an unknown local part cannot be associated with collection history and are discarded without a delivery row.

Delivery lifecycle:

~~~text
queued -> processing -> filed | appended | comment_replied
                    -> unknown_sender | unauthorized_sender | disabled_address
                    -> queued (retry, fewer than 3 retries)
                    -> failed (fourth failed attempt)
~~~

Duplicate provider deliveries resolve to the existing target row and do not repeat content mutations. Processing failures leave a durable record eligible for retry/recovery.

## CommentEmailReplyToken

Reusable address token that maps replies to a root comment thread without tying a forwarded notification to its original recipient.

| Field | Type | Rules |
|---|---|---|
| id | UUID | Primary key |
| teamId | UUID | Required |
| documentId | UUID | Required document containing the thread |
| rootCommentId | UUID | Required top-level comment; one token per thread |
| tokenHash | string | Unique hash of a cryptographically random token; plaintext exists only in the generated Reply-To address |
| createdAt | timestamp | Token creation time |
| updatedAt | timestamp | Token refresh time if rotated |

Relationships: belongs to Team, Document, and root Comment. Delete or invalidate when the root comment/document is permanently removed or workspace intake is disabled. Inbound replies match the envelope sender to an active user, recheck comment authorization, and use normal comment model events.

## Existing entities extended or reused

- **Team**: add persisted emailIntakeEnabled workspace switch. Effective availability also requires deployment-level inbound configuration.
- **Collection**: no mutable content ACL is added. The active address relation is exposed only to authorized collection readers; address management is restricted to collection managers.
- **Document**: page creation uses the address owner as createdById only when required by collection creation policy. Add email source attribution to the page header and event metadata to identify the sender. Existing document ACL remains authoritative.
- **Attachment**: store the original .eml, accepted attachments, and copied images with private ACL. Set the existing document association and a new document-scoped access flag for email-origin attachments, then enforce document-read authorization on redirects; the existing private attachment flag alone allows any workspace member to access the redirect.
- **Comment**: email replies are standard comments with parentCommentId set to the root. Reopen the root in the same transaction before creating a reply if it was resolved.
