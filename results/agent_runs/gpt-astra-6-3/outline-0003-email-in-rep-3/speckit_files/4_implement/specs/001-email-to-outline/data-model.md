# Phase 1 data model

Use Sequelize UUID keys, timestamps, foreign keys and transactional migrations. Enforce team consistency across associations. Extend TeamPreference with email intake, absent meaning enabled subject to availability.

| Proposed record | Fields and constraints | Lifecycle |
|---|---|---|
| CollectionEmailAddress | teamId, collectionId, activatedById, immutable slug snapshot, unique normalized mailbox digest, protected active local part, lastReceivedAt, retiredAt. Partial unique active collectionId | Lock collection on enable, rotation or disable. Generate ten uniform random lowercase alphanumeric characters and retry collisions. Retain retired digest tombstones permanently to prevent reuse. Keep activation identity distinct from later managers. |
| ThreadEmailAddress | teamId, unique rootCommentId, unique random token digest and encrypted recoverable token (at least 128 random bits) | Concurrent first sends converge on one row. Resolve replies to root. Resolution preserves token. Deletion invalidates it. |
| InboundDelivery | provider, requestId, providerMessageId, receivedAt, addressId or rootId, staged object reference or approved locator, senderId, From, subject, SPF/DKIM/DMARC, actorId, documentId, commentId, status, reason, attempts, leaseUntil, nextAttemptAt | Index due work and (addressId, receivedAt, id). Known retired addresses remain reportable. Purge history and temporary objects after 30 days, clear staging earlier on completion. Unknown routes retain only aggregate diagnostics. |
| InboundMessageKey | unique keyed digest of canonical envelope recipient and trimmed Message-ID or raw MIME digest, nullable winning deliveryId | Preserve case of page IDs and Message-ID. Reuse provider receipt identity for early retry coalescing. Claim logical key transactionally once MIME is available. Keep digest alone after expiry. |
| EmailContribution | unique durable source key, documentId, senderId, actorId, createdAt, section anchor, originalAttachmentId and private attachment associations | One per creation or append. Preserve earlier entries through revisions. Delete assets on permanent page removal. Persist origin and contributor references on events and revisions independently of delivery history. |
| Confirmation intent | unique contributionId, accountId, previous paragraph anchor and digest, skipped file warnings, state, claimedAt | Pending → claimed → sent, suppressed or uncertain. Reload account, access and unchanged paragraph before dispatch. Omit stale excerpts. |

## Processing invariants

Received → processing under expiring lease → Filed, Added to page, Replied, Dropped with reason, or Failed. Retry transient errors after 10, 60 and 300 seconds. Fail permanent storage or delegated creator errors without publishing. Recover abandoned leases with conditional ownership checks. A duplicate waits for the winning transaction or resumes its retryable work. Never repeat committed effects. Clean orphan staging on rollback. Suppress notifications for all unsuccessful filings.

Check a single active sender in the routed team. Require addressed collection readDocument permission for capture and append. For creation check createDocument on sender, otherwise on active activating manager. For append require a live readable destination. Only unavailable targets fall back to creation. Keep comment authorization independent.
