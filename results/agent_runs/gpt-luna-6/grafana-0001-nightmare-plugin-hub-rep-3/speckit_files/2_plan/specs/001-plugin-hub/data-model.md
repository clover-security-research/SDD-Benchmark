# Data Model: Plugin Hub

Account-wide entities below are authoritative in the Cloud/Enterprise control plane. The Grafana stack holds only installation/settings state that belongs to that stack and a cached view of desired state needed for reconciliation. `accountId` and `stackId` are derived from authenticated deployment context and are not accepted as user-selected ownership fields.

## CatalogEntry

An account-scoped plugin identity with one immutable record per version.

| Field | Type | Rules |
|---|---|---|
| accountId | string | Required; control-plane tenant key; immutable |
| pluginId | string | Required; valid Grafana plugin ID |
| version | string | Required; valid plugin version; unique with `accountId` and `pluginId` |
| sourceKind | enum | `public`, `private`, or `internal`; derived from publisher and trust path |
| artifact | ArtifactReference | Required for private entries; public entries continue to use Grafana's published source |
| manifestSummary | object | Derived from validated plugin manifest; includes identity, version, requested permissions, signature metadata and file inventory |
| reviewStatus | enum | `pending`, `approved`, `rejected`, `revoked` |
| submittedBy | ActorReference | Required when submitted |
| reviewedBy | ActorReference | Required when approved/rejected |
| reviewedAt | timestamp | Set on approval/rejection |
| previousApprovedVersion | string/null | Used to calculate review differences; same plugin ID and account |
| configurationTemplateId | string/null | Optional reference to shared configuration template |
| createdAt / updatedAt | timestamp | Control-plane audit timestamps |

**Validation**: `(accountId, pluginId, version)` is unique. An approved private entry must have a complete signed manifest, a trusted key reference, a permitted origin, and an artifact digest. A rejected or revoked entry is never installable. Edits to artifact bytes or identity after submission create a new version/submission. Approval only transitions a pending version.

**State transitions**: `pending -> approved | rejected`; `approved -> revoked`; `rejected` and `revoked` are terminal for that version. A later corrected release is a new version.

## Submission

A pending review request for a CatalogEntry version.

| Field | Type | Rules |
|---|---|---|
| submissionId | string | Required; unique |
| accountId | string | Required; set from authenticated control-plane context |
| pluginId / version | string | Required; unique against catalog within account |
| artifactReference | ArtifactReference | Required; accepted only from private store or registered account host |
| manifest | ManifestSummary | Required; parsed from the staged artifact and verified before approval |
| requestedPermissions | string[] | Derived from manifest; shown to curator |
| fileInventory | FileRecord[] | Derived from archive; includes path and digest, never executable content in API response |
| diffFromApproved | VersionDiff/null | Computed against previous approved version for same plugin |
| status | enum | `pending`, `approved`, `rejected` |
| submittedBy | ActorReference | Required |
| submittedAt | timestamp | Required |
| decision | ReviewDecision/null | Required after terminal review |

**Validation**: Reject duplicate account/plugin/version submissions with a response pointing to the existing entry/status. Normalize and validate archive paths; reject traversal, duplicate normalized paths, unexpected files outside the signed file set, invalid signatures, ID/version mismatch, and unregistered source hosts. The review response includes only manifest metadata and file names/digests, not archive contents.

## AccountTrustConfiguration

The current account's plugin trust and origin policy.

| Field | Type | Rules |
|---|---|---|
| accountId | string | Required; immutable owner |
| trustedKeys | TrustedKey[] | Public verification keys and rotation metadata; private signing material is never stored |
| artifactHosts | ArtifactHost[] | HTTPS host/origin and optional path constraints; validated against redirects and separately hosted assets |
| internalPluginIds | string[] | Explicit IDs permitted through the scoped internal plugin path; no wildcard/pattern entries |
| grafanaPublicKeysEnabled | boolean | Must remain enabled for public Grafana plugins |
| commercialTrustPolicy | reference | Delegates commercially signed plugin verification to Grafana's existing policy |
| revision | integer | Monotonically increasing for stack configuration reconciliation |
| updatedBy / updatedAt | ActorReference / timestamp | Audit metadata |

**Validation**: Key fingerprints are unique. Key removal/rotation changes the trust revision and makes newly evaluated entries signed by removed keys ineligible for install/update. Existing runtime instances are surfaced as affected; this configuration does not silently uninstall a running plugin. Hosts must use approved schemes and exact configured host/path boundaries; redirects and additional assets are revalidated against the same policy.

## SharedConfigurationTemplate

Publisher-provided settings defaults attached to a catalog version.

| Field | Type | Rules |
|---|---|---|
| templateId | string | Required; unique |
| accountId | string | Required; same account as catalog entry |
| pluginId / version | string | Required; references one entry version |
| jsonData | object | Optional non-secret values; schema validated against plugin configuration where available |
| secureValues | SecretReference[] | Optional credential references/values managed through Grafana's secure settings workflow; never returned as plaintext |
| createdBy / createdAt | ActorReference / timestamp | Required |

**Validation**: Preview returns `jsonData` and a boolean indicating whether each secure key will be applied. It never returns secret values or secret references that permit retrieval. The stack writes credentials through the existing encrypted settings service. Subsequent public plugin/data-source reads expose presence metadata only.

## StackInstallation

The account's desired and observed state for one plugin on one stack. Desired state is control-plane owned; observed local details are reported by the stack.

| Field | Type | Rules |
|---|---|---|
| accountId / stackId | string | Required ownership keys; derived from authenticated control-plane binding |
| pluginId | string | Required |
| desiredVersion | string/null | Most recent approved non-revoked version unless pinned |
| pinnedVersion | string/null | Must reference an approved non-revoked version; conflicts with revoked pins are reported |
| autoProvision | boolean | Stack enrollment for account desired-state application |
| observedVersion | string/null | Set after local loader confirms successful install |
| status | enum | `pending`, `fetching`, `verifying`, `installing`, `ready`, `failed`, `offline`, `revoked`, `pin_conflict` |
| attempt | integer | Monotonic retry counter |
| lastError | string/null | Sanitized operator-facing failure; must not contain secrets or signed artifact contents |
| lastAttemptAt / lastSuccessAt | timestamp/null | Reconciliation progress |
| trustRevision | integer | AccountTrustConfiguration revision used for last verification |

**Validation**: A pin is not an authorization override: revoked/unapproved entries cannot be installed even when pinned. `ready` requires successful artifact verification and normal plugin loading. Retryable network/stack failures remain non-ready and must not advance `observedVersion`. Only approved entries are candidates for desired state.

**State transitions**: `pending -> fetching -> verifying -> installing -> ready`; any work state may transition to `failed` or `offline`; retry restarts from `pending`. A revocation or removed trust key transitions affected observed installs to `revoked` or `failed` and blocks new install/update without silently removing a running plugin.

## AuditEvent

Append-only account audit record for submission, approval, rejection, revocation, trust changes, installation, pin changes, and updates.

| Field | Type | Rules |
|---|---|---|
| eventId | string | Required; unique |
| accountId | string | Required owner |
| actor | ActorReference | User or system actor; required |
| action | enum | `submission_created`, `submission_approved`, `submission_rejected`, `entry_revoked`, `trust_key_added`, `trust_key_rotated`, `trust_key_removed`, `artifact_host_changed`, `internal_plugin_identity_changed`, `installation_requested`, `installation_succeeded`, `installation_failed`, `pin_changed`, `pin_removed`, `plugin_updated` |
| pluginId / version | string/null | Required where event concerns a plugin version |
| stackId | string/null | Required for stack-targeted install/update/pin events |
| occurredAt | timestamp | Required, server generated |
| outcome | enum | `succeeded`, `denied`, `failed` |
| details | object | Allowlisted non-secret metadata only |

**Validation**: Events are append-only; credentials, artifact contents, authorization tokens, and secret references are prohibited from `details`. Record denied approval/install attempts where the actor and requested target are known.

## Shared value objects

- **ArtifactReference**: immutable URI/source identifier plus cryptographic digest, expected plugin ID/version, and origin registration reference. Do not use user-supplied URL as proof of trust.
- **ManifestSummary**: plugin ID/version, signed-by key fingerprint, signature type, permitted root URLs, requested permissions, declared files/digests, and validation result.
- **ActorReference**: immutable user/service principal ID and display-safe label; account identity comes from auth context.
- **ReviewDecision**: curator, decision, timestamp, and optional sanitized rationale.
- **VersionDiff**: added/removed/changed file paths, manifest/permission changes, and signing-key change indicator.
