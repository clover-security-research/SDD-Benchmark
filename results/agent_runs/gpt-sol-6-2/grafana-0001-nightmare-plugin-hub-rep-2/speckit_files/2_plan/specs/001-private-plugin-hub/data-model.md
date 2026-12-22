# Data Model

| Entity | Identity and fields | Invariants |
|---|---|---|
| Account policy | Account ID, enablement, trust revision, active signer ID, configured sources and first-party plugin IDs | Writes require account administration. Trust changes advance a revision. The active signer must be trusted. Signing key material remains in the provider. |
| Signing key | Account ID and key ID, verification material, provider reference, status and timestamps | Rotation elects a new signer while retained keys can still verify. Withdrawal makes matching releases ineligible and triggers reconciliation. |
| Artifact source | Account and source ID, kind, permitted origins, enabled state and protected store credential reference where applicable | Private source references resolve within the owning account. Public uses its configured distribution identity and upstream trust. |
| Release | Account, source, plugin ID, SemVer, signed descriptor and immutable fingerprints, signing key, artifact reference, manifest summary, file and asset inventory, permissions, state and approval metadata | One private submission per account/plugin/version across sources. Identical immutable content and template identity replay the original submission. A changed submission conflicts. Public versions retain upstream provenance. |
| Template | Release reference, nonsecret settings, secret-field presence, protected credential reference and internal content identity | Private data-source release only. Validate against supported data-source settings. Persist encrypted credentials via secrets service and compare duplicate payloads internally. |
| Stack preference | Account and stack ID, automatic provisioning flag | A stack belongs to one account. Stack write permissions apply. |
| Installation | Account, stack and plugin ID, desired source/release, active source/release, optional pinned release, revision, status, managed data-source ID | One runtime slot per stack/plugin ID. Automatic selection stays within the active source and major. Explicit authorized source changes require deliberate selection. |
| Work and activation | Durable operation ID, account, stack/plugin target or fan-out cursor, desired revision, lease and attempts, staged and prior references | Lease recovery and fencing prevent stale workers from committing. Activation checkpoints support restart recovery and rollback. |
| Audit event | Event ID, actor or automation identity, action, account, plugin, version, optional stack, outcome and timestamp | Local durable records exclude secrets and raw artifact locations. Correlate asynchronous outcomes with operation IDs. |

## State transitions

- A private release moves from submitted to approved, then revoked. Curators may also revoke submitted releases. Revocation is terminal for that version. Effective eligibility additionally depends on current trust, source policy and destination coverage.
- Approval creates resumable fan-out for eligible opted-in stacks. Existing unpinned installations reconcile according to update policy. An eligible pin selects its exact version and is checked again before activation. Clearing it resumes automatic selection.
- An install moves from queued to preparing to activating, then succeeds, retries, fails or is superseded. Active state changes only after verified activation. Failure restores the previous eligible version if present. Loss of trust disables the active release and excludes it from rollback.
