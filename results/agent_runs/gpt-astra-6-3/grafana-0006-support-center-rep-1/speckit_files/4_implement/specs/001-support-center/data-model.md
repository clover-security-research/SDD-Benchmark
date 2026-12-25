# Support Center data model

Use additive migrations in Grafana SQL. Store UTC timestamps, stable actor IDs plus safe display snapshots and opaque UIDs. Scope is immutable. Instance means org ID 0, organization means the authenticated positive current org ID. Child lookups join through the scoped parent. Use database time for leases and deadlines.

| Record | Fields and constraints |
|---|---|
| Bundle | UID primary key, scope, org ID, creator, created, base expiry, effective expiry, normalized collector IDs and options, nullable unique originating run, builder ID, state, sanitized failure, size, encrypted flag, generation, lease owner/until, version. Index org and descending creation plus UID, and due work. |
| Archive chunk | Composite key bundle, generation, ordinal. Stream 1 MiB binary segments. Publish only the winning complete generation. Purge abandoned generations. |
| Connectivity result | Archive-only target kind, org, UID or safe URL, verdict, status, DNS result, address, latency, certificate expiry, reason, HAR path. Each HAR has ordered exchanges as defined in the contract. |
| Link | UID, bundle FK, creator, bounded plain label, unique SHA-256 token digest, created, expires, revoked time, claim pending, successful count, last download, optional unique run ID. Index bundle and expiry. |
| Publisher | Origin built-in, instance or organization. Global entries come from configuration and embedded key. Local SQL rows have org, name, normalized name, raw public key, fingerprint, creator and creation time. Unique per org on normalized name and fingerprint. |
| Run | UID, actor, scope, org, recipe ID/title, canonical digest, publisher fingerprint and origin, approved time, normalized steps, due time, collection and sharing states, result IDs, safe error, version. Index pending due time. Store approved options only, never credentials. |
| Override | Run and step index, logger, level, start sequence, end time, stopped time and target process IDs. Replica registry holds random per-boot ID and heartbeat expiry. |

## Invariants and transitions

- Normalize mandatory collectors by union. Validate enabled scope, membership of selected sources, allowed destinations and total additions before insert. Never persist raw signed inputs containing secrets. Protect necessary private options with Grafana secrets services.
- Pending → complete or failed. Workers renew leases and use generation checks on every publish. Recover stale work under the same UID. Delete invalidates the parent and grants transactionally before reclaiming bytes. Reject late writes. Legacy lookup retains original expiry and uses a deletion marker until KV removal succeeds.
- Serialize link changes, cleanup and deletion by conditional parent version update with bounded retry. Count unrevoked, unexpired grants under that write lock. Reject a fourth. Effective expiry is max(created + 72h, latest active expiry). Recompute on revoke and check on every read even before cleanup. Increment count and set last time atomically after a successful full stream.
- Verify unique JSON keys, typed steps and signature before approval. Resolve fingerprint from first 16 lowercase hex characters of SHA-256(raw key). Reject conflicting key, prefix or normalized identity against global and local entries. Global definitions take precedence on config changes. Serialize local trust removal with approval.
- Approval commits all steps together. Collection goes scheduled → pending → complete/failed. Claim due run and insert one bundle in one transaction. Sharing separately goes requested → available → claimed or failed. Absent actions are skipped. A failed share preserves the bundle. Stop marks logging steps only. For overlapping steps choose highest active approval sequence then step index, falling back to configured sink filters. Expiry and stop are idempotent.
