# Persistence and invariants

Use Sequelize UUID keys, timestamps and foreign keys. Generate migrations with `yarn sequelize migration:create --name=add-inbound-email`. Register models in server/models. Validate every relationship against the resolved team and use canonical UUIDs for writes.

| Record | Fields and constraints |
|---|---|
| Team | Optional inboundEmail preference defaults true when available. Increment an intake generation on disable. Store the generation on each receipt. Availability remains server-controlled. |
| CollectionEmailAddress | teamId, collectionId, enabledById, canonical local part and domain, createdAt, retiredAt, lastReceivedAt. Unique full address including retired rows. Partial unique collectionId where active. Keep a retired lookup digest if purging address text. |
| Comment root | Nullable unique random reply token, generated once by atomic conditional update on the root. Children resolve through parentCommentId. Never reuse deleted tokens. |
| Delivery | provider, providerRequestId, providerMessageId, Message-ID, exact envelope recipient, receivedAt, teamId, generation, addressId or rootId, From, subject, optional SPF/DKIM/DMARC, senderId, actorId, state, reason, attempt count, nextAttemptAt, lease expiry and version, private staging reference, omissions, documentId or commentId, finishedAt. Allow missing routing and author fields for drops. Index addressId with descending receivedAt/id, receipt expiry and due nonterminal rows. |
| Receipt key | Unique opaque keyed digest of recipient and Message-ID or stable provider identity, with distinct namespaces. Preserve suffix case, normalize domain and strip surrounding header whitespace. Map provisional and canonical keys to one logical receipt. Retain terminal digest alone after expiry to prevent replay. |
| EmailContribution | Unique logical receipt UUID independent of Delivery deletion, documentId, optional stable section node ID, senderId, actorId, receivedAt, subject, originalAttachmentId and linked private Attachment IDs. Index documentId and receipt time. Preserve attribution after account removal using normal historical identity presentation. |
| Attachment | Mark protected objects at creation. Bind to destination via contribution. Originals contain complete unmodified RFC 822 bytes. Staged objects have no reader access. Cleanup follows permanent page deletion independently of delivery retention. |
| Confirmation | Unique contributionId, matched userId, optional prior paragraph snapshot, omissions, transport key, status and timestamps. Purge temporary excerpt on completion. |
| Comment and Event | Persist email origin and contribution or logical receipt reference on resulting activity. Store actual reply author on Comment. Retain source for adoption counts beyond delivery expiry. |

## Transitions

- Serialize enable, rotate and disable on the collection. Rotation retires the row and inserts a new one with the same enabler. A fresh enable uses the current manager. Emit contextual events for each operation.
- Received → processing → filed, appended, replied, dropped or failed. A transient error moves processing to retry due after 1, 5 and 25 minutes respectively. Use a custom Bull backoff and persistent attempt count across recovery. Permanent invalid input drops immediately. Unrecoverable processing errors fail. Neither terminal outcome retries.
- Claim due rows atomically. Fence stale workers with a lease version. Under transaction lock recheck the receipt, team generation, address or root, current membership and destination before mutation. Use shared locks on gating rows that conflict with disable, and scoped writer locks on changed rows in consistent order. Concurrent canonical key conflicts reuse the winner and release duplicate staging without counting another delivery.
- Commit content, provenance, events, terminal outcome and confirmation intent together. On rollback clean orphan objects by scheduled sweep. Retry dispatch by ID after commit. A crash after commit observes terminal state and cannot republish.
- Confirmation pending → sending → sent, suppressed, retryable or uncertain. Retry only known non-delivery or use transport idempotency. Never re-enter content processing.
- Batch-delete diagnostics at 30 days across all outcomes, including stored identifiers and temporary payloads. Keep page-bound originals and files. Never cascade log deletion into provenance. Replies and drops retain no permanent raw message.
