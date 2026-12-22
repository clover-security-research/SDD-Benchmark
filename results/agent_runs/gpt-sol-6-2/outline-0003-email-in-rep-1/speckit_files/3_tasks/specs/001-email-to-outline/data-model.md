# Email to Outline data model

Use Sequelize UUID primary keys, timestamps and explicit foreign keys. All lookup and authorization paths carry the workspace ID. Treat mailbox, subject, body and storage references as private data.

| Entity | Fields and relationships | Invariants and lifecycle |
| --- | --- | --- |
| Collection email address | Workspace, collection, normalized local-part, immutable slug snapshot, ten-character token, enabling user, created/disabled times, last receipt | Unique address for domain and local-part, including retired addresses. Partial unique active address per collection. Secure random lowercase alphanumeric token with collision retry. Rotation retires and inserts atomically. Re-enable creates a new generation. Workspace disable gates every generation |
| Thread route | Workspace, root comment, opaque token and creation time | Unique route per root, stable across recipients. A missing/deleted thread cannot accept a reply. Opaque token supplies routing only |
| Inbox and history | Provider integration ID and request ID, recognized recipient and route generation, Message-ID and fallback key, verified account and From evidence class, sender display, subject, mail verdicts, state, outcome and reason, lease, attempts, retry time, private MIME reference, optional contribution | Unique recipient plus dedup identity across provider retries. Index due work and address/history receipt time. Persist unknown sender and access drops for known collections without result details. Subject/from/verdict history expires after 30 days |
| Deduplication receipt | Recipient key, digest of Message-ID or fallback, terminal marker | Keep minimal terminal receipts independently of delivery history to prevent a later retry recreating content. Release with permanent route/workspace removal when delivery can no longer write |
| Email contribution | Unique delivery identity, workspace, sender, acting user, page or reply comment, kind, received time, source and associated assets | Exactly one target type. Distinguish creator/actor from email sender. Page contributions retain private MIME original and optional append context. Reply contributions retain only attribution and link to comment |
| Email asset | Contribution, page, attachment or private original key, validated MIME and byte length | Every download resolves the active page and rechecks authenticated read permission. Purge with page deletion lifecycle. Staged files without a committed relation expire |
| Confirmation intent | Unique page contribution, state, recipient account ID, safe omission descriptors and bounded preceding paragraph snapshot | Resolve current account mailbox, page title/link and read permissions before dispatch. Maintain independently from delivery retry. Clear snapshot after terminal disposition |

## Transitions

- Inbox moves from recorded to processing under a lease, then to terminal or retry due. Retry transient errors three times after the initial attempt with increasing delays. Lease expiry never permits a stale worker to commit once another worker owns the delivery.
- Terminal collection outcomes are Filed, Added to page, Unknown sender, Address turned off, Dropped and Failed. A successful reply has a separate internal Replied outcome.
- Lock the delivery, feature state and route within content commit. Verify the generation and permissions before mutation. Content, source relation, result state and confirmation intent commit together. Retry never replays a committed contribution.
- Confirmation moves from pending to sending and then sent, suppressed, or failed. Persist the dispatch claim before submitting. Retry only a definitively unaccepted attempt, or use an outbound transport with an explicit idempotency guarantee. An ambiguous submission is terminal for automatic dispatch with ordinary SMTP.
- Keep originals with the page, including after history purge. Clean up unused raw messages and staged objects by expiry. Keep dedup receipts free of raw mail and display metadata.
