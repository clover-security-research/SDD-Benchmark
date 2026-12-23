# Plugin Hub Control-Plane Client Contract

This is the service boundary used by Grafana stacks. The account control plane is the source of truth for account catalog, review, trust, eligibility, and fleet desired state. It is an external dependency to this repository. The client is transport-neutral here; the owning platform service maps these operations to its authenticated API.

## Identity and authorization

- Grafana authenticates to the control plane with its server-side stack identity and platform credential. Browser credentials and caller-provided account IDs are never forwarded as service authority.
- The control plane derives the account from the authenticated stack/user context and verifies that every requested stack belongs to that account.
- Grafana checks its local feature toggle, edition/license state, and RBAC before making mutations. The control plane independently checks account membership/role for account-level operations.
- Requests and responses are scoped to one resolved account. Cross-account IDs resolve as not found or forbidden without disclosing whether a resource exists elsewhere.

## Operations

| Operation | Input | Output / behavior |
|---|---|---|
| `ListCatalog` | account context, optional source/state filter | Public catalog descriptors plus account-private entries; secret values are omitted |
| `SubmitVersion` | plugin ID, version, artifact URL, SHA-256, non-secret template schema, actor context, idempotency key | Creates `submitted` version; rejects duplicate account/plugin/version |
| `GetReview` | submission ID | Parsed manifest summary, normalized file inventory, permissions, previous approved version diff |
| `DecideSubmission` | submission ID, approve/reject, reason, actor context, idempotency key | Atomic lifecycle transition and audit event; approval publishes the version to eligible stacks |
| `GetTrustConfiguration` | account context | Active/revoked public keys, registered origins, internal IDs; no private key data |
| `PutTrustConfiguration` | full validated public trust configuration, actor context, idempotency key | Saves configuration and emits audit events for added, changed, or revoked trust entries |
| `ListStacks` | account context, actor context | Eligible stack IDs and display names for target selection |
| `SetStackAssignment` | stack ID, plugin ID, approved version, auto-update setting, optional template/secret reference, actor context, idempotency key | Creates or changes desired state after account/stack/version checks |
| `SetPin` | stack ID, plugin ID, optional approved version, actor context, idempotency key | Sets or clears the version pin; synchronizes desired version |
| `GetInstallDescriptor` | stack ID, plugin ID, approved version | Returns the approved artifact URI/digest, signature type, manifest constraints, account public key set, template metadata, and status for the requesting stack |
| `ReportStackStatus` | stack ID, plugin ID, desired/installed versions, bounded state/error code | Updates per-stack reconciliation status without accepting artifact or secret contents |
| `RecordUsage` | aggregate counts and configured telemetry mode | Reports submissions, approvals, installs, update lag, and pin coverage only; disabled/local-only in air-gapped custom-source mode |

## Consistency and failure behavior

- Submission, review decision, trust changes, assignment changes, and pin changes are atomic control-plane operations with idempotency support.
- Approval is visible to eligible stacks only after the control plane commits the approved lifecycle state.
- Each stack reconciles independently. A control-plane timeout or artifact failure must not remove or replace the last verified local plugin.
- Retryable transport failures return a retryable service error and do not fabricate a successful state. Validation, permission, and lifecycle errors are non-retryable.
- Catalog/control-plane responses are treated as untrusted input by Grafana: validate plugin ID, semantic version, digest shape, URL scheme/host, origin allowlist, and signature material before install.
- Telemetry and audit payloads contain identifiers, actor/action, state, timing, and safe error codes only. They exclude artifact bytes, file contents, private keys, credential values, and secret references where those references are sensitive.

## Versioning

The transport adapter must negotiate or pin a compatible API version and reject unknown required fields safely. Adding optional response fields is backward compatible; changing lifecycle meaning, identity scope, signature verification requirements, or idempotency semantics requires a versioned contract change coordinated with the control-plane owner.
