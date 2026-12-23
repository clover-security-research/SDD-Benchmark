# Data Model: Private Plugin Catalog & In-App Provisioning

The account control plane is authoritative for account-wide records. Grafana persists only state needed to execute and report plugin lifecycle work on one stack. Account and stack IDs below are opaque platform identifiers resolved from trusted context; they are not caller-selected organization IDs.

## Account Control-Plane Entities

### Catalog Entry

Represents one exact plugin ID/version for one account.

| Field | Description | Validation |
| --- | --- | --- |
| `accountId` | Owning product account | Required; derived from authenticated account context |
| `pluginId` | Grafana plugin ID | Required; must match signed manifest and plugin ID rules |
| `version` | Submitted semantic version | Required; exact match to artifact manifest |
| `source` | Public Grafana, private account source, or registered host reference | Required; source must be policy-approved |
| `artifactDigest` | Digest of the approved archive | Required; immutable per entry/version |
| `manifestSummary` | Plugin metadata, file list, declared permissions, and origins | Derived from the verified archive; not supplied as trusted metadata |
| `signature` | Signature type, key ID, and verification result | Required; valid and trusted before approval is installable |
| `reviewState` | `pending`, `approved`, `rejected`, or `revoked` | State transitions are audited; only approved entries may install/update |
| `submittedBy`, `submittedAt` | Submission actor and time | Required |
| `reviewedBy`, `reviewedAt`, `reviewReason` | Decision actor, time, and reason | Required for approve/reject; revocation actor/time also recorded |
| `previousApprovedVersion` | Prior version used for review diff | Optional; resolved within same account and plugin ID |
| `templateId` | Optional shared configuration template | Must belong to same account |

Uniqueness: `(accountId, pluginId, version)`. Approval binds to the exact immutable artifact digest; replacing bytes requires a new submission/version.

### Submission

Represents a submitted build before curation. It owns the uploaded archive or immutable artifact reference, parsed manifest, validation results, file inventory, permission summary, diff, and submission actor. It transitions `pending -> approved|rejected`; an approved catalog entry can later transition to `revoked`. Duplicate account/plugin/version submissions are rejected or returned as an explicit duplicate result and never overwrite an existing entry.

Validation requires archive identity/version agreement, safe archive contents, complete file hashes, valid signature, trusted key, allowed origin, and registered artifact hosts. Failed validation remains non-installable and stores a sanitized actionable reason.

### Trusted Signing Key

An account-owned public verification key with fields `accountId`, stable `keyId`, public key material or platform key reference, state (`active`, `retiring`, `revoked`), and validity timestamps. Key IDs are unique per account. Private signing material is never stored or returned by Grafana. Rotation permits multiple active/retiring keys until prior artifacts are no longer expected to verify.

### Artifact Source Policy

An account-owned source registration with a stable source ID, source class, normalized host/origin allowlist, state, and actor/timestamps. Hosts are normalized before comparison. A fetch is allowed only when selected by an approved catalog entry and matched against an active registration; redirects are rechecked and cannot escape the allowlist.

### Internal Plugin Designation

An account-owned record keyed by `accountId` and exact `pluginId`, with the admin actor and timestamps. It allows only the documented first-party internal-signature exception for that ID. It does not authorize arbitrary unsigned plugin artifacts and does not modify global Grafana configuration.

### Shared Configuration Template

An account-owned template linked to an entry/version or plugin ID. It contains public configuration values, secret field descriptors, and protected secret references. Secret plaintext is only available to the trusted install operation when applying settings and is excluded from every catalog, preview, audit, and telemetry response.

### Account Audit Event

An immutable event with account, actor, action, plugin ID/version where applicable, target stack where applicable, event time, and sanitized outcome. Artifact bytes, secret values, signing private material, and unrestricted source URLs are excluded.

## Grafana Stack-Local Entities

### Stack Installation

Represents the current plugin installation state on one Grafana stack.

| Field | Description | Validation |
| --- | --- | --- |
| `accountId`, `stackId` | Trusted ownership and target context | Required; checked against server-side platform context |
| `pluginId` | Installed plugin identity | Required; must match manifest |
| `installedVersion` | Currently active version | Optional before first successful install |
| `approvedDigest` | Digest from the approved entry | Required for Hub-managed installation |
| `targetOrgId` | Optional org for applying plugin settings | Local Grafana org; does not scope plugin code loading |
| `state` | `pending`, `installing`, `active`, `failed`, `revoked-present`, or `unavailable` | Failed/revoked states never activate an unverified version |
| `pinnedVersion` | Optional exact approved version | If set, automatic update skips this plugin until the pin changes or clears |
| `autoProvisionEnabled` | Stack opt-in for account-wide approval/update dispatch | Defaults false; must be changed by an authorized stack/account admin |
| `lastAttemptAt`, `lastErrorCode` | Retry/update visibility | Error code is sanitized; no secret or artifact content |

Uniqueness: `(stackId, pluginId)`. The currently active version remains unchanged until a replacement archive and every declared asset validate successfully.

### Installation Job

Tracks one requested install or update: account/stack, plugin ID, requested version and digest, optional org settings target, actor or provisioning reason, status, attempt timestamps, and sanitized failure code. It is idempotent by request/job ID. Jobs never activate a revoked or non-approved version.

### Stack Audit/Telemetry Event

Captures install, update, pin, opt-in, and failure events with actor/action, plugin/version, stack target, and timestamp for audit. Product telemetry aggregates bounded action/status/version-lag fields without account ID, plugin content, secret values, or custom source URLs.

## Relationships and State Rules

- An account owns catalog entries, submissions, keys, source policies, internal designations, templates, and account audit events.
- A submission becomes exactly one immutable catalog entry after approval. Revocation changes future availability and marks matching active stack installations for administrator action; it does not uninstall them.
- A stack installation references an approved account entry by plugin ID, version, and digest. A pin references an approved version for the same plugin/account.
- Each stack belongs to one Plugin Hub account for plugin-code trust. A stack may contain multiple Grafana organizations, but installation loads plugin code instance-wide; only plugin settings are org scoped.
- Updates operate only on unpinned active installations and activate only after complete retrieval, integrity, origin, and signature checks. Any failure leaves the active version and its settings in place.
- Shared secret values are materialized through protected settings when an authorized installation applies a template; responses expose only field names/types and non-secret values.
