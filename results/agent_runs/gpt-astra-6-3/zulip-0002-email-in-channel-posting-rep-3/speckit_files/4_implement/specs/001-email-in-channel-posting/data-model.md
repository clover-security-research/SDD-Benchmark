# Phase 1 data model

Use additive Django models in zerver/models/ with PostgreSQL migrations. Names below are proposed. Validate all cross-table realm relationships in the owning action. Never backfill a legacy address as an enabled route.

| Entity | Fields and invariants |
| --- | --- |
| EmailInRoute | One-to-one Stream, realm derived from stream, enabled default false, random unique routing token recoverable only through manager access, revision, updated_by and time. Create lazily on provisioning. Rename leaves token unchanged. Replace atomically increments revision and changes token. Disable increments revision so queued work cannot revive. |
| EmailInRealmPolicy | One per Realm, recovery enabled default false, recovery Stream and integration UserProfile, approved image origins constrained by deployment policy. Resolve default email channel within realm and validate before enabling. Missing or deleted targets disable recovery. |
| EmailInGrant | Route, canonical mailbox, visible label, integration bot, revision and revoked_at. Unique active pair of route and mailbox. Require same-realm active bot. Revocation invalidates pending submissions even after regrant. |
| EmailInReply | Unique digest of random token, realm, original stream ID, recipient UserProfile, reference Message ID, issued_at, revoked_at. Index reference and recipient for revocation. Preserve original channel independently of message moves. Deleted targets invalidate bindings. Never consume on use or expire by age. |
| EmailInSubmission | Unique adapter and delivery ID per envelope delivery, received_at, host, sanitized attempted alias, route revision or reply binding, grant revision if applicable, verified mailbox, nullable realm, state, lease deadline, attempt count, posted message ID, raw object key and expires_at. Store routing fingerprints instead of raw credentials. Index state with lease and raw expiry. |
| EmailInOutcome | Submission, event kind, UTC time, sender address with verification status, resolved user, effective author, target stream, reference and final topic fingerprint where authorized, reason code, feedback state. Explicit null means unresolved. Preserve result identifiers after message deletion. No body, token, file or raw URL. |
| EmailInFeedback | At most one outbox row per submission, kind, delivery key, retry time and status. Render authorized excerpts from still-live original at dispatch. Otherwise send generic guidance. |

## Lifecycle

- Persist private original and receipt, then enqueue on commit. Reconcile orphan objects and unpublished receipts. A repeated key returns the existing outcome without charging quota or publishing another post. Different deliveries to one reply address have independent keys.
- Received → verified and routed → preparing → ready → posted or diverted. Any nonterminal state may reject. Claim work with expiring leases. Retry transient failures within the original's lifetime. Exhaustion records processing failure separately from policy denial. Recheck terminal state under lock. Commit message ID, outcome and any feedback intent together. Never reopen terminal receipts after a crash.
- Feedback moves from pending to sent or failed with bounded retries using the same provider idempotency key. Record suppression separately. Retain minimal deduplication records independently of expiring content.
- Original expiry is receipt time plus the shorter of seven days and the realm's effective retention period. Apply shortened policy to existing rows, enforce expiry on reads and schedule deletion at deadline with retry and overdue alerting. Discard unresolved-realm originals immediately after classification. Restrict retrieval to audited troubleshooting staff scoped to that realm. Purge temporary derivatives and prevent copies in logs, dead letters and long-lived backups. Posted files follow ordinary message retention.
