# Plugin Hub data model

Use opaque IDs and UTC timestamps. Include account ID in every key, foreign reference, lookup and uniqueness check. Resolve stack ownership independently on each operation.

| Record | Fields and invariants |
| --- | --- |
| Account policy | Active flag, revision, internal IDs, allowed origins bounded by operator settings, offline mode, positive concurrency limit default 5. Changes increment revision. |
| Trust key | Fingerprint, purpose, public material, optional encrypted signing handle, state and timestamps. First account key becomes active and trusted. Rotation moves it to verify-only or retired. Retirement is terminal and invalidates pending work and cached trust. Grafana keys cannot sign account builds. |
| Release | Unique publisher, plugin ID and semantic version within account. Store signature class, source, manifest digest, immutable template revision, review digest, author, decision actor/time and state. Identical retries return existing release. Changed contents require a new version. |
| Manifest | One per release with key fingerprint, signed roots, ID, version, file path/hash map, external URL/hash map and parsed permissions bound by signed metadata. Review digest covers these, publisher, source and template including opaque secret revision. |
| Template | Optional per data source release. Destination, auth mode, allowlisted defaults, encrypted secret references and configured flags. Reject credentials embedded in URLs or public fields. |
| Enrollment | Stack, target org, grant reference, grantor, enabled flag default false and revision. No bearer credentials persisted. |
| Installation | Unique stack and plugin ID. Publisher, active release, requested and confirmed pin, latest eligible version, revision, health, owned connection UID/version and generation. One active publisher. |
| Delivery | Rollout, stack, desired release, action, actor/grant, expected revisions, idempotency key, attempt, lease epoch/expiry, timestamps, outcome and safe reason. Index account, state and next attempt. Local journal tracks prior and candidate generations and encrypted recovery references. |
| Audit and observations | Append-only actor or automation plus grantor, action, account, publisher, plugin, version, stack or account scope, UTC time, correlation ID and outcome. Snapshot entitlement, eligibility, adoption and unsigned policy for local reporting. |

## Transitions

- Quarantine → verified submitted → approved → revoked. Failed validation never creates a reviewable release. Public discovery alone gives no approval. Compare against the most recent approval by time for the same publisher and ID, including historical decisions. First review lists everything.
- Approval snapshots eligible enrolled empty targets and queues first installs. Existing installs reconcile independently of enrollment. Select the highest compatible approved stable SemVer above current within its major and publisher. Require explicit selection for major changes. Ignore build metadata for precedence.
- Queued → leased → staged → activating → succeeded or failed. Claim an account slot transactionally across replicas. Renew leases and reject expired epochs. Reconcile interrupted journals before retry. Bound transient retries with backoff. Policy failures wait for correction. Retry only unsuccessful targets and deduplicate by desired generation.
- Pin requests increment revision immediately to fence competing changes. Install exact approved release then confirm pin atomically with success. Failure preserves previous installation and pin. Reject conflicting replacement until explicit pin change or unpin. Unpin increments revision and triggers reconciliation.
- Revocation increments policy revision, cancels affected jobs and flags affected installations even when pinned. Serialize final activation with policy changes through the account authority. Deny subsequent loads when authority is unavailable.
