# Promotion data model

Persist versioned records with generated IDs, UTC timestamps and stable Jenkins user IDs. Use atomic replacement and per-record revision checks. Keep payloads out of metadata.

| Record | Fields and invariants |
|---|---|
| System settings | Admin-only positive size, staging TTL and request lifetime, initially 200 MB, 24 hours and seven days. |
| Bundle | Manifest and ordered entries per [wire contract](contracts/promotion.md). Content digest identifies an upload. Store protected payloads under target-local keys after unlocking once. |
| Folder policy | Local folder ID, current full name, protected flag, revision and unique named sources. Track rename/move with ItemListener, purge bindings on deletion, never inherit by name reuse. Evaluate every existing ancestor and affected folder before writes. |
| Source and trust | Destination folder, canonical root URL, pinned key and fingerprint, target identity, status. Source records target name, verification key, fingerprint, approved roots and destination bindings, secret scope, accepting admin and time. Pending becomes active after mutual verification and acceptance. Rotation or revocation disables use until reverified and accepted. |
| Preview | Owner, destination, selected roots, source binding or upload ID, creation and expiry, target configuration and policy revisions including absent paths, sorted expanded membership, rows with type, operation, masked diff and warnings. Restrict access by current ACL. |
| Request | ID, requester, origin, destination, preview revision, creation and fixed expiry, reviewer and approval time, state, reviewed and actual preview references, failure code. Retain submitted encrypted snapshot for uploads and selection for pulls. |
| History | Batch and item IDs, time, initiating and executing users, reviewer, origin, manifest projection, reviewed and actual masked changes. Filter every related path at read time. Keep separately from temporary material. |

## Request transitions

Create OPEN when any affected operation is protected. Pin material across temporary cleanup. Requester refresh replaces an OPEN linked preview by revision check without extending expiry. Expire overdue OPEN records on access and periodic sweep. A different authorized reviewer claims the displayed revision atomically, recording APPROVED then APPLYING. Reject duplicate claims. Pull fresh using current trust, expand all descendants and compare destination paths and types. Same membership permits new content after validation and fresh permission checks. Changed membership or target drift clears approval and returns to OPEN for renewed review with original deadline, or EXPIRED if overdue. Never use a cached pull on failure. Uploads reuse submitted bytes. End in APPLIED or FAILED after commit or rollback. Release terminal payloads and sweep abandoned previews.

## Commit and recovery

Stage and validate outside the write lock. Disable external XML resolution, use Jenkins item deserialization restrictions and reject incompatible descriptors. Under a controller mutation lock recheck identity, expiry, permissions, naming, parent capacity, target revisions and protection. Serialize competing approvals and ordinary configuration writers. Block scheduling affected jobs and defer triggers, indexing and listener publication during mutation. Require compatible adapters for plugin operations with side effects.

Write a durable journal of original XML, local metadata, intended creations and pending history before touching live items. Apply parents first via coordinated creation and in-place XML updates. Preserve local credential stores and runtime fields. Skip unchanged rows. On failure remove creations child-first and restore originals on disk and in memory including the failing item. On restart recover incomplete journals before serving affected items. Keep affected paths blocked and retry recovery if restoration fails. A durable commit marker selects forward completion of history, counters and audit delivery keyed by batch/item ID. Never roll back a committed batch for listener failure. Discard backups after recovery or completion.
