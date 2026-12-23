# Plugin Hub Data Model

Account-wide records below are owned by the Plugin Hub control plane. Grafana stores the stack-local desired install as an `apps/plugins` Plugin resource and obtains actual runtime state from the plugin store. Account and stack identity are resolved by the server; neither is accepted as authority from a request body.

## Entities

### CatalogEntryVersion

One version of a plugin in one account's catalog.

| Field | Type | Rules |
|---|---|---|
| accountID | opaque identifier | Derived from trusted account context; partition key for all reads/writes |
| pluginID | string | Must match the signed plugin manifest ID |
| version | semantic version string | Unique with `accountID` and `pluginID`; duplicates are rejected without changing an existing review state |
| sourceKind | `public` \| `private` | Public entries refer to grafana.com metadata/artifact sources; private entries use registered account artifact hosts |
| artifactURL | URI | HTTPS unless deployment has an explicitly configured local source; host and every redirect must be permitted |
| artifactDigest | SHA-256 | Required and checked against fetched bytes |
| signatureType | signature type | Must match the manifest and verification result |
| manifestSummary | object | Parsed, bounded metadata for review; includes plugin identity, version, signing key, roots and requested permissions |
| fileInventory | list of path/digest pairs | Derived from the submitted artifact; paths must be normalized and safe |
| sharedTemplateID | optional reference | Refers to non-secret settings schema and write-only credential slots |
| lifecycleState | `submitted` \| `approved` \| `rejected` \| `revoked` | Only `approved` is installable |
| submittedBy / submittedAt | actor ID / timestamp | Set by service from authenticated actor context |
| decisionBy / decisionAt / decisionReason | optional actor ID / timestamp / text | Present after approval or rejection; reason is bounded plain text |

**Relationships**: A catalog entry version belongs to one account and one plugin ID. It can have one submission/review record, zero or more stack assignments, and zero or more audit events. The previous approved version is resolved by account and plugin ID for review diffing.

**Validation**: `(accountID, pluginID, version)` is unique; submitted manifest identity/version must match the record; malformed permission data or incomplete manifests cannot transition to `approved`; only an authorized curator can decide; a rejected/revoked version cannot be installed. Revocation blocks new installs and updates but does not uninstall existing installs.

### AccountTrustConfiguration

Account-level verification and legacy compatibility policy.

| Field | Type | Rules |
|---|---|---|
| accountID | opaque identifier | Trusted account partition key |
| trustedKeys | list of `TrustedSigningKey` | Public key only; private key material is never accepted or returned |
| trustedOrigins | set of origin tuples | Normalized scheme/host/port; exact allowlist used for initial requests and redirects |
| internalPluginIDs | set of plugin IDs | Applies only to matching account installations; never bypasses invalid or modified signature checks |
| updatedBy / updatedAt | actor ID / timestamp | Audit metadata for changes |

`TrustedSigningKey` contains key ID, public key/fingerprint, key type, status (`active` or `revoked`), and optional creation/revocation timestamps. Removal or revocation invalidates new verification against that key. Public Grafana signing keys remain available from Grafana's normal trusted-key source and are not duplicated in each account's key list.

**Validation**: Key ID must match signed manifest metadata; a key marked revoked is not trusted; allowed origins are canonicalized and compared without substring matching; internal IDs cannot grant trust to another account or override a signature failure.

### StackPluginAssignment

Account control-plane desired state for one plugin on one stack.

| Field | Type | Rules |
|---|---|---|
| accountID | opaque identifier | Derived from trusted context |
| stackID | opaque identifier | Must refer to a stack belonging to `accountID` |
| pluginID | string | Catalog identity |
| desiredVersion | version string | Must refer to an approved version |
| autoUpdate | boolean | Updates only within the installed major version unless explicitly changed |
| pinnedVersion | optional version string | When set, equals the desired version and blocks automatic version changes |
| sharedConfigRef | optional secret/template reference | No credential values in assignment reads |
| reconcileState | `pending` \| `installing` \| `installed` \| `failed` | Per-stack status; failure preserves last verified version |
| installedVersion | optional version string | Last successfully verified and active version |
| updatedAt / errorCode | timestamp / safe code | No secret or artifact contents in error data |

**Relationships**: One account assignment targets one stack and plugin. The version is resolved from the account catalog; a stack cannot request an entry from a different account.

**Validation**: No assignment may target submitted, rejected, or revoked versions. A pin remains stable across reconciliation until an authorized pin mutation. Each stack reconciles independently so a failure on one stack does not block other assignments.

### Stack PluginInstall resource

Grafana-local desired state represented by the existing `apps/plugins` Plugin install resource.

| Field | Type | Rules |
|---|---|---|
| metadata.namespace / name | stack namespace / plugin ID | Namespace is resolved by Grafana; name is plugin ID |
| spec.id / spec.version | plugin ID / desired version | Must match the account assignment |
| spec.url | optional artifact URL | Set only after source allowlist validation; public plugins continue to use their public source |
| install-source annotation | `plugin-hub` | Identifies Hub reconciliation without altering legacy installs |
| status | installer/reconciliation status | Records success/failure; only verified artifact may become active |

**Validation**: The signature and origin policy is checked before desired state is applied and again at install/load boundaries as required. Failed updates leave the current installed plugin active.

### SharedConfigurationTemplate

Publisher-provided settings applied at install time.

| Field | Type | Rules |
|---|---|---|
| templateID / accountID / pluginID / version | identifiers | Scoped to account and version |
| publicSettings | JSON object | Non-secret fields only; schema-validated and shown to the stack admin before install |
| credentialFields | list of field descriptors | Describes credential names/types and required status; never contains values in read responses |
| secretRefs | write-only references | Credential values stored in GSM or plugin secure settings; references are not exposed to catalog readers |

**Validation**: Secret values are excluded from reads, audit metadata, telemetry, and errors. Missing required credentials fail installation with a safe field-level error. Public settings and secret slots are schema validated before application.

### AuditEvent

Immutable record emitted for submission, decision, trust/key change, install, pin mutation, update, revocation, and failed authorization where supported by the audit sink.

| Field | Type | Rules |
|---|---|---|
| namespace | account or stack scope | Derived by service |
| subjectUID | actor ID | Authenticated user or service identity |
| verb / outcome | action / result | Structured action and result values |
| object | plugin ID and version | Stable object reference |
| extra | bounded string map | May include stack ID and safe reason code; never secrets, manifest blobs, or artifact content |
| observedAt | timestamp | UTC event time |

## State transitions

```text
submitted ──approve──> approved ──revoke──> revoked
    │
    └──reject──> rejected
```

Only an authorized curator can approve/reject, and only an account admin can revoke or change account trust. A rejected version requires a new submission/version to re-enter review. Existing installations of a revoked version remain active until an administrator explicitly changes or removes them.

Stack assignment transitions are `pending → installing → installed` or `pending/installing → failed`. A retry returns a failed assignment to `pending`; the currently active verified version remains unchanged until the candidate is verified and installation succeeds.
