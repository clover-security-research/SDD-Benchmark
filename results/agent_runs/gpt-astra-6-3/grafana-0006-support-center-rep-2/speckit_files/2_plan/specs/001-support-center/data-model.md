# Support Center data model

Use additive Grafana SQL migrations, UTC Unix seconds on the existing API and opaque unique IDs. Derive organization and actor from authenticated context. Store stable actor identity alongside a display snapshot.

| Record | Fields and invariants |
|---|---|
| Bundle | UID, scope, org ID (positive for org, zero for instance), captured collection org, creator, creation and ordinary expiry (+72h), ordered collector IDs, selected source UIDs, protected endpoint input, optional unique run ID, state, safe reason, byte size, encrypted flag, storage reference, generation and version. Index scope/org/creation and expiry. |
| Archive chunk | Bundle UID, generation, ordinal form primary key. Store bounded binary chunks of tar.gz or age ciphertext. Publish only the generation referenced by a complete bundle. |
| Collector | Registry UID, display metadata, availability, scope, mandatory/default flags and collection function. Adapt existing single-item functions to a multi-file sink. Validate unique safe relative paths. |
| Evidence | Bundle-owned archive members only. Summary targets reference source UID or endpoint ordinal and HAR entry indices. Missing observations are null with a reason. |
| Link | ID, bundle UID, unique 32-byte digest, creator, bounded optional plain label, created, fixed expiry, revoked time, count and last successful download. Index bundle/expiry. No URL or secret. |
| Publisher | Origin, owner org, display name, raw 32-byte Ed25519 key, keyId (first 16 lowercase hex characters of SHA-256 of raw bytes), added/removed times and actors. Unique active keyId per owner. Global registry wins collisions. |
| Preview | Random ID, actor, scope, collection org, envelope digest and short deadline capped by recipe expiry. Single use. |
| Run | ID, unique preview ID, recipe ID/title, publisher origin and fingerprint, actor, scope and collection org, applied time, normalized steps, due time, lease owner/deadline/generation, optional share digest, bundle/link references and per-step status/reason. Index due/state. Protect sensitive job inputs with Grafana secrets encryption and erase after use. |
| Override | Unique active logger name, run ID, level, start, deadline, stop time and revision. Each participating process retains its own previous effective level and boot ID. |
| Log buffer | Replica-local bounded ring of formatted, classified records with tenant attribution. Never persist the raw ring. |

## Transitions

- Accept Apply by consuming the preview and inserting the run and all logger reservations atomically. Reject conflicts without effects. Logging and collection progress independently. Stop marks only active overrides ended. Release reservations on expiry or stop. A restarted process loads configured levels and skips revisions predating its boot. Other live replicas continue until stop or expiry.
- A due worker claims by conditional update, renews its lease and rechecks original authority. Insert or resume one pending bundle per run. Fence every publication by generation. Retry abandoned work without duplicating visible results. Pending becomes complete after archive close or failed with a sanitized reason. Remove abandoned chunks. Sharing follows completion in a separate idempotent transaction keyed by run. Sharing failure leaves the bundle complete.
- Serialize issue, revoke, delete and cleanup through a versioned parent update with retry. Count unrevoked links with now before expiry inside that transaction. Reject a fourth. Availability ends at the later of ordinary expiry and latest active expiry. Recompute on revocation. Enforce deadlines on reads even before cleanup. Tombstone deletion immediately, invalidate grants and purge chunks or legacy KV asynchronously. Retain tombstones until legacy removal succeeds.
