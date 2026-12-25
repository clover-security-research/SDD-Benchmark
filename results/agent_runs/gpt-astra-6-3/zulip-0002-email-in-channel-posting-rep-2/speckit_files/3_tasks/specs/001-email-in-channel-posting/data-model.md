# Email-in data model

All names below are proposed Django models. Use timezone-aware timestamps, existing Realm, Stream, UserProfile, Message and Attachment relations, and additive migrations. Never cascade from an inbound record to a posted message or file.

| Entity | Fields and invariants |
| --- | --- |
| ChannelEmailRoute | One-to-one Stream, unique random URL-safe token (24 random bytes), enabled=false. Realm derives from Stream. Keep the token on disable and rename. Return it only through authorized settings. Archived channels are ineligible. |
| RealmEmailPolicy | One-to-one Realm, unique normalized gateway host, review mode default/selected/off, nullable review Stream ID. Default binds the exact #email channel in this realm when available. Persist its ID on binding. Selected requires a same-realm channel. Deletion disables review until reset. No automatic channel creation. |
| ChannelReplyReference | Unique digest of a new random token per outbound notification, realm ID, intended user ID, message ID, creation time. Require all three objects in one realm. No expiry or use count. Missing objects invalidate the reference. Never reuse IDs or infer a target from a saved topic. |
| InboundDelivery | Unique trusted relay namespace and delivery ID, received_at, nullable realm, sender mailbox and verification status, nullable account and destination IDs, route kind, reply reference, state, reason, lease expiry, attempt count and unique nullable posted message ID. Store a sanitized unknown alias only for review. Keep deduplication keys after raw expiry and message deletion. |
| InboundRawMail | One-to-one delivery, opaque private object key, expires_at indexed for sweeping. Contains original envelope and MIME, separate from user uploads. Delete object and pointer seven days after receipt by default, retry failed deletes and alert on overdue objects. Deny reads at expiry even if deletion lags. |
| InboundFile | Delivery, MIME part or placeholder ID unique within delivery, nullable Attachment, state staged/claimed/discarded. Remote jobs retain only opaque IDs and read source URLs from restricted mail before expiry. |
| InboundEvent | Append-only delivery ID, timestamp, event type, reason code, sender address, account, realm and target ID snapshots. Null means unavailable. Index by realm and time. No bodies, URLs, tokens or raw exception strings. |
| InboundFeedback | Unique delivery, status pending/dispatched/suppressed/failed, reason and timestamps. Generate safe content at dispatch. Never store excerpts in audit events. |

## State and concurrency

1. Insert one receipt per trusted key before charging the sender or scheduling work. Duplicate keys return the prior outcome. Keep unresolved receipts for audit with no realm access to raw data. Queue only committed IDs. A periodic recovery command requeues missing work and expired leases.
2. Move received → processing under a row lock. Record rate admission once per receipt using an idempotent Redis operation keyed by normalized verified mailbox across channels and realms. Use a separate feedback budget. Retry transient errors with bounded backoff. Expired raw input or exhausted retries produce a recorded terminal failure.
3. Revalidate the lease and all policy at commit. Processing → posted, fallback, rejected or failed. Terminal deliveries never send again. Associate files through the normal send action. Sweep unclaimed staged objects after abandoned attempts, checking claims before deletion. Remote preview failures leave text and delivery status intact.
4. Create feedback once with a permanent failure. Dispatch with the receipt key for downstream deduplication. Record uncertain transport results for reconciliation before retry. Audit every rejection, suppression, bounce and publication. Restrict event reads to authorized operators and log raw access separately.
