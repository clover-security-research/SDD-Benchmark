# Plugin Hub data model

All primary and foreign references include account ID, including cache, queue and artifact keys. Use opaque IDs, UTC timestamps and revision checks for concurrent writes. Never accept account ownership from request bodies.

| Record | Fields and invariants |
|---|---|
| Account policy | Account, enabled, revision, isolation mode, active signer, internal IDs, allowed host and network rules, positive concurrency limit default 5. Entitlement and flag are evaluated live. |
| Trust key | Account, purpose (private or Grafana), fingerprint, public material, optional protected signer handle, activated and retired times. Seed one private signer. Rotation switches signing atomically and retains old verification trust. Retirement lists impacted releases first and invalidates dependent work. |
| Stack | Account, stack, destination org, canonical root URL, participating flag, granting principal, revision. Resolve through trusted directory. A runtime plugin registry belongs to one stack. |
| Release | Unique account, source, publisher, plugin ID and SemVer. Store signature class, immutable location, artifact digest, manifest, optional template ID, evidence digest, submitter, time and status. Same evidence is idempotent. Different content requires a new version. Public listings have no decision until imported for review. |
| Manifest | Signer fingerprint, ID, version, private origins, normalized relative paths with SHA-256 digests, asset locations and hashes, parsed plugin summary and permissions. Require exact inventory excluding the signature envelope. Compare canonical scheme, hostname, effective port and base path with trailing slash normalized. |
| Template | Account, release, data source type, allowlisted defaults, auth mode, encrypted credential map and immutable secret revision. Reject embedded credentials in defaults and URLs. Bind revision to review without exposing values or secret hashes. |
| Decision | Release, evidence digest, previous approved baseline, curator, timestamp and action. Digest covers source, publisher, location, archive, signed inventory, assets and template revision/defaults. Append history on submitted → approved → revoked. Revoked is terminal. |
| Installation | Unique account, stack and plugin ID. Record source/publisher owner, current and prior release pointers, optional pin, generation, managed data source UID, health and failure code. Reject collisions with local or differently owned slots. Pins reference trusted approved releases of the same owner. |
| Rollout and target | Approval time, eligible stack snapshot, trigger, actor, desired release, slot generation, attempts, lease owner/expiry, fencing token, next retry, outcome and completion time. Unique rollout/stack. Coalesce active work by slot and desired release and link all waiting requests. |
| Audit | Append-only account, actor or automation principal, action, UTC time, outcome, explicit account scope or stack, applicable plugin/version and correlation ID. Store bounded reason codes only. |

## State and recovery

Record queued → staging → verified → activating → configuring → succeeded. Skip configuration when absent. Reserve one of the account's SQL-backed slots transactionally before staging. Renew leases and reclaim expired slots with a new token. Reject stale tokens at the destination. Serialize the final commit against policy, decision, trust and pin revisions. On mismatch stop and re-evaluate. Recheck source policy and integrity even for cached bytes.

Transient outage enters retryable with bounded exponential backoff. Policy denial enters blocked. Integrity failure discards staging and records failure. Revoked or untrusted running copies are flagged without forced session termination. Never restore an untrusted pointer. Missing credentials leave configuration incomplete and the connection unavailable. Retry by stable stack/org UID after checking ownership, without repeating successful activation or replacing user settings. Retain outstanding timestamps across retries and superseding work.
