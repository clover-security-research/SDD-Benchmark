# Data Model

| Entity | Identity and fields | Rules |
|---|---|---|
| Account policy | Account ID, enabled state, offline mode, concurrency limit, policy revision | Eligibility comes from the product provider. Positive finite concurrency cap. Offline network policy applies to workers and catalog reads. |
| Source | Account and source ID, registered location, restrictions, state | Resolve artifacts relative to an enabled source. Enforce deployment policy on every request. Source edits advance policy revision and trigger revalidation. |
| Signing key | Trust domain and verified fingerprint, key material, status, timestamps | Private keys belong to one account trust domain. Public verification keys have verified provenance. Store public verification material only. |
| Private release | Account, canonical plugin ID and version, provenance, source, immutable digest, manifest and file inventory, signer fingerprint, signed origins, permission summary, template revision, status, review actor/time | Unique account/plugin/version. Reject metadata mismatches and duplicate versions. Review compares with the latest prior approved version by approval time. |
| Public release | Plugin/version, Marketplace metadata and eligibility, public provenance | Federated for reads. Operations snapshot selected version and verified artifact identity. Public and private catalog selection carries provenance explicitly. |
| Template | Private release identity, immutable revision, typed safe settings and secure-field-to-secret references | One optional template per release. Data-source plugins only. Resolve references under owning account authority at install time. Return only allowlisted safe values and secure-field presence. |
| Stack policy | Account and stack ID, automatic first-install preference | Membership resolved by product integration. Capture eligible targets durably at approval and verify active eligibility before dispatch. |
| Deployment | Account, stack, plugin ID, active provenance and version, optional pin, managed data-source identity, latest operation, remediation status | One runtime deployment per plugin ID per stack. A provenance collision requires explicit authorized resolution. Reconciliation preserves provenance and respects pin and trust state. |
| Operation | Account, stack, release identity, operation type, initiating and execution actors, rollout ID, idempotency key, lease/fencing token, checkpoint, timestamps, sanitized outcome | Deduplicate manual retries and rollout intents. Serialize per deployment and atomically enforce the account limit. |
| Audit event | Event ID, timestamp, actor, action, account, plugin/version, stack when applicable, sanitized result | Append on submission, approval, revocation, installation, pin changes and update. Retain a durable delivery record for committed transitions. |

## State transitions

- Private release transitions from submitted to approved to revoked. Approval and revocation use conditional writes. Revoked releases require a new version for renewed approval.
- Keys move from trusted to retired or revoked. Retired and revoked keys cease verification. Multiple trusted keys support rotation overlap. A deployment on a revoked release is flagged for remediation. A key losing trust prevents subsequent Hub-managed loading.
- Operations move from queued to running to succeeded, failed or skipped. Expired claims resume from durable checkpoints under a fresh fencing token. Retryable failures return to queued with bounded backoff. Terminal failures report a sanitized reason.
- A deployment can be absent, active or flagged for remediation. Verify the candidate, current approval, policy and secret access before publication. Preserve or restore the previous deployment on failure when it still meets trust policy. Recovery uses the same managed data-source identity and avoids exposing credentials in checkpoints.
