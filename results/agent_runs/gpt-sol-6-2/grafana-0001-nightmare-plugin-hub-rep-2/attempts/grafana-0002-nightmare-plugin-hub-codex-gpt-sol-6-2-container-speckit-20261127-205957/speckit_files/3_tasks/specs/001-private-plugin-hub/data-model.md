# Data Model

| Entity | Identity and fields | Invariants |
|---|---|---|
| Account policy | Account ID, enabled, connectivity mode, install capacity, policy revision | Membership and eligibility come from server-side providers. Capacity is positive. Offline mode permits local sources and local audit only. |
| Artifact source | Account ID and source ID, kind, allowed locations, enabled status | Source and version are explicit on fetch. Every redirect and related asset inherits the selected source policy. |
| Signing trust | Account and key ID, verification material, signing-key reference, lifecycle state | Signing material stays in external signing custody. Active and trusted-retired keys verify. Removed trust blocks further activation. Grafana public verification uses its own trust authority. |
| Catalog version | Account, source, plugin ID, normalized version, archive reference and digest, signed manifest metadata, classification, review state, approver and timestamps | Private versions are immutable, including their attached template revision. Public versions carry public source identity and verified signature classification. Only approved private versions are eligible. Internal status confers no signature exemption. |
| Review | Catalog version, ordered review revision, reviewer, outcome, compared version | Submitted → approved or revoked. Approved → revoked. Persist approval identity and timestamp. Show an explicit empty baseline before the first approval. |
| Template | Catalog version, data-source defaults, protected references keyed by secure field name | Only data-source kinds can attach templates. References are account-scoped. Preview serializers expose defaults and configured field names only. |
| Stack enrollment | Account and stack ID, runtime installation namespace, canonical origin, opt-in state | Ownership and origin are authoritative. Enable fleet auto-install only for enrolled opt-in stacks. |
| Deployment | Account, stack, plugin ID, selected source, active version, optional pinned version, generation, operation status and failure category | One active source per plugin in an installation namespace. Source switches and major upgrades require explicit admin action. Pins must reference approved versions and are checked again at activation. |
| Job | Account, stack, plugin, operation ID, requested target, expected generation, state, lease, fence and attempt count | Queued → running → succeeded or failed. Retryable failures return to the queue. Repeated request IDs return the same job for the same payload. A changed payload conflicts. |
| Audit event | Event ID, actor/process, account, stack when applicable, source, plugin, version, action, outcome, timestamp, safe failure category | Persist with the corresponding state change or via a durable outbox. No secret values, raw upstream errors or credential-bearing locations. |

## Activation and recovery

A worker stages the candidate and records prior state before changing the stack. The account authority serializes activation grants with pin, approval and trust mutations. Check generation, eligibility, source and trust immediately before activation, and reject stale workers using a fence enforced by the stack executor. Persist acknowledgments and reconcile interrupted work against stack state. Failed changes restore the previous active plugin and managed data-source state, using a stable data-source identity on retry. Revocation blocks future grants and marks existing affected deployments for remediation.

Automatic updates choose the highest eligible newer SemVer in the installed source and major version. Initial fleet installation uses the newest approved eligible version for a plugin with a single approved source. Ambiguous initial sources require explicit selection.
