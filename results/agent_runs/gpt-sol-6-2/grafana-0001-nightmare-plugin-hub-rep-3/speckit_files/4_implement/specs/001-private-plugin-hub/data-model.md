# Data Model — Private Plugin Hub

| Entity | Identity and relationships | Fields and invariants |
|---|---|---|
| Account Hub policy | Product account ID | Enabled state, connectivity mode, positive concurrency limit default five, active signing key ID, monotonic policy revision. Entitlement is resolved separately |
| Signing key | Account ID and key ID | Verification material, protected signer reference, added/activated/retired timestamps. One active signing key. Previous trusted keys can still verify. Retirement blocks future activations |
| Artifact source | Account ID and source ID for private sources, Grafana-managed identity for public distribution | Kind, approved scheme/host/port/path boundary, credential reference, enabled state. Source rules are checked on each fetch and redirect. Public trust and provenance are independent of private sources |
| Catalog version | Provenance, owner scope, plugin ID and normalized SemVer | Artifact reference and digest, manifest summary, signed file inventory, requested permissions, signature classification and key ID, submitter, lifecycle, review attribution and audit timestamps. Private submission uniqueness is account/plugin/version. Bytes and reviewed metadata are immutable |
| Shared template | One optional template per catalog version | Data-source defaults, allowlisted nonsecret settings, set of credential field names, account-scoped encrypted secret reference. Only data-source plugin versions can have templates. Values are write-only |
| Stack Hub policy | Account ID and stack ID | Opt-in flag, revision, and attribution. Stack ownership and target Grafana URL come from the product stack directory |
| Stack installation | Account ID, stack ID and runtime plugin ID | Explicit provenance, running version, target org, optional pin, generation, stable Hub-owned data-source UID when applicable, last deployment reference. Provenance conflicts fail without claiming an unmanaged installation |
| Deployment | Account ID, rollout or operation ID and stack/plugin target | Requested version/provenance, initiator, trigger, generation, idempotency key, lease/fence, attempts, queued/started/finished timestamps and sanitized reason. Scheduler reads concurrency policy transactionally |
| Audit event | Account ID and event ID | Actor or system actor, operation, plugin/version, timestamp, outcome, target stack when applicable and correlation ID. Payload excludes credential values and source authorization material |

## Lifecycle and consistency

- Private versions move from pending to approved, then revoked. Curators can revoke pending versions. Revocation is terminal. Duplicate submissions return a conflict and preserve the original review snapshot.
- Submissions require the active signing key. Verification of an already signed version allows a trusted older key. Before deployment, check approval, trust, source policy, target Grafana URL and signed identity including version and digest. A retired key or revoked version invalidates new pins and activations.
- Deployment state moves from queued to running to succeeded or failed. Lease expiry allows a fenced retry. Stale requests can terminate as superseded with a reason. Retries reuse the logical installation and data-source identities. A lower concurrency limit prevents additional claims until in-flight work falls below the new limit.
- A pin selects an eligible version and commits on successful activation. Removing it schedules reconciliation within the running major. A revoked or untrusted running version remains visible with its degraded eligibility and cannot be newly activated. An invalid pin has no authority over eligibility. Same-major reconciliation may advance to an eligible newer release.
- Commit approval and rollout intent together. Use an activation journal and recover interrupted work before allowing a conflicting generation to proceed. Preserve previously working files, runtime registration and protected configuration if deployment fails.
