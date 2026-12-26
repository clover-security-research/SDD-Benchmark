# Promotion data model

Store versioned records under JENKINS_HOME/promotion with private permissions, atomic replacement and opaque random IDs. Use UTC instants and canonical Jenkins user IDs. Track local item IDs across renames via ItemListener and retire them on deletion. Invalidate affected previews on moves.

| Record | Fields and invariants |
|---|---|
| Bundle | [Manifest](contracts/bundle.md) and one configuration per unique relative path. Digest identifies exact upload bytes. |
| Folder policy | Local folder ID, protected flag, revision, named links. Never populated from imported XML. |
| Link | Destination folder, alias, normalized source root, both public keys and fingerprints, allowed source roots, operator scope, secret grant, accepting admin and time, revision. Pending → verified → suspended on identity, scope or address change. Reaccept before reuse. |
| Preview | Owner, destination, source reference, selection, issue/expiry, encrypted payload reference, path/type set, target versions including absence and ancestor policies, masked rows, warnings, blockers. Bind confirmation to ID and revision. Recompute visibility per viewer. |
| Request | ID, revision, requester, created and fixed expiry, source and destination, immutable upload or linked selection, current preview, reviewed and applied snapshots, approver and time, state, sanitized failure code. |
| History | Commit ID and local item ID, importer, requester, optional approver, time, source link or upload digest, manifest, masked applied diff and reviewed-to-applied delta. Filter manifest to readable paths and hide configuration details without ExtendedRead. |

## Review transitions

Explicit submission with any protected affected ancestor opens one request for all rows. Allow destination Create holders to propose protected updates. Require full manual rights for actual writes. For direct apply recheck the preview owner and all rights. Changed target requires fresh comparison.

Serialize transitions by request ID with durable revision checks. Only requester refreshes an open linked request, replacing preview and membership under the same ID and deadline. Require reviewer confirmation of that revision. An offline stale target needs a new submission. Expire open requests at deadline even between cleanup runs.

Require a different authenticated reviewer with Configure on every protecting folder and manual rights for the final changes. Re-fetch linked roots and compare exact path/type sets. Changed membership leaves open for refresh. Unavailable source, stale target, lost rights or changed trust prevent approval. Recompute all rows for latest content and retain both masked versions. Use pinned upload for offline review. Persist open → approved → applying → applied with one commit ID. Terminal failed, expired and applied states reject retries. Resume approved work only after renewed checks or fail closed.

## Recovery and retention

Before each mutation flush original XML, local metadata and intended creations to an encrypted journal. On failure reverse touched entries including the failing item, remove only transaction-created paths, restore and reload originals and discard pending events. Recover incomplete journals before serving affected items after restart. Quarantine affected paths if restoration fails and retry recovery before allowing writes. Report failure without success events.

Publish history, request outcome, metrics and audit outbox from a durable commit marker. Replay committed bookkeeping idempotently by commit and item ID. Skip unchanged rows. Delete transient payloads on apply or after 24 hours. Pin encrypted request copies separately until terminal resolution, then release them. Rewrap offline material locally at intake and discard passphrases. Retain masked history independently.
