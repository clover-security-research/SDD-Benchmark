# Data Model: Job Bundles and Promotion

This is the proposed logical model for Jenkins core. Persistent records are controller-owned and must be versioned for upgrades. Item configuration remains persisted using normal Jenkins item APIs.

## Bundle

Portable archive or linked-controller transfer containing selected item configuration.

| Field | Type | Rules |
|---|---|---|
| `formatVersion` | integer | Required; reject unsupported versions before loading item XML. |
| `bundleId` | string/UUID | Required, unique per export. |
| `sourceControllerId` | string | Required controller identity; for an uploaded bundle preserve as provenance, not trust. |
| `sourceControllerUrl` | URI/string | Optional provenance; never use as a trusted destination without link validation. |
| `exportedBy` | string | Required user/automation identifier. |
| `exportedAt` | timestamp | Required UTC timestamp. |
| `pluginVersions` | map of short name to version | Required manifest inventory; used for compatibility warnings. |
| `items` | list of `BundleItem` | At least one item; each relative path unique and normalized. |
| `secretPayload` | encrypted envelope reference | Optional; authenticated encryption, KDF metadata, salt, nonce, ciphertext, and authentication tag. Never displayed in preview/history. |
| `archiveDigest` | digest | Computed and verified before preview/apply; integrity does not replace authentication of linked transfers. |

### BundleItem

| Field | Type | Rules |
|---|---|---|
| `relativePath` | normalized item path | Required; no absolute paths, empty segments, `.`/`..`, traversal, duplicate paths, or collision with a different item type. |
| `itemType` | Jenkins descriptor/type identifier | Required; destination must be able to instantiate/load it or preview a missing-type warning. |
| `configEntry` | archive entry name | Required; must remain within the archive namespace and map one-to-one with the manifest entry. |
| `configDigest` | digest | Required; verify before parsing. |
| `secretReferences` | list of opaque IDs | Optional; each reference must resolve exactly once from the authenticated secret payload. |
| `credentialIds` | list of IDs | Optional references only; credential records and secret values are excluded. |
| `requiredPlugins` | map of plugin IDs to versions | Optional item-specific subset for preview warnings. |

## Source-Controller Link

Folder-scoped accepted connection record, stored by the destination controller. The source holds the corresponding trust/acceptance record.

| Field | Type | Rules |
|---|---|---|
| `linkId` | UUID | Required and unique on controller. |
| `ownerFolderPath` | Jenkins item full name | Required; folder owner must have configuration rights to manage the link. |
| `name` | string | Required, display-only; not an identity. |
| `sourceUrl` | URI | Required HTTPS URL after normalization; redirects and final controller identity are verified at connection and use time. |
| `sourceControllerId` | string | Required verified identity; reject pulls if accepted identity changes. |
| `sourcePublicKey` | encoded key | Required accepted verification key, bounded and validated. |
| `state` | enum | `PENDING_ACCEPTANCE`, `ACTIVE`, `REVOKED`, `IDENTITY_MISMATCH`. Only `ACTIVE` permits browsing/pulls. |
| `createdBy`, `createdAt` | identity/timestamp | Required audit fields. |
| `acceptedBy`, `acceptedAt` | identity/timestamp | Required before `ACTIVE`; acceptance must be by a source administrator. |
| `lastVerifiedAt` | timestamp | Updated after successful identity check. |

## Promotion Preview

Staged comparison shown before an apply or approval request.

| Field | Type | Rules |
|---|---|---|
| `previewId` | opaque UUID/token | Required; unguessable and scoped to destination controller. |
| `revision` | integer | Increments on refresh; apply must reference the reviewed revision. |
| `destinationFolderPath` | Jenkins item full name | Required; caller must have applicable create/configure permission. |
| `sourceKind` | enum | `LINKED_CONTROLLER` or `UPLOADED_BUNDLE`. |
| `sourceReference` | link/bundle ID | Required; never stores passphrase or secret plaintext. |
| `createdBy`, `createdAt`, `expiresAt` | identity/timestamps | Required; staged data removed by retention policy. |
| `items` | list of `PreviewItem` | Required; contains the complete selected scope and per-item outcomes. |
| `manifestDigest` | digest | Required; binds apply to the exact staged source. |
| `state` | enum | `READY`, `REQUESTED`, `APPLYING`, `APPLIED`, `FAILED`, `EXPIRED`, `INVALIDATED`. |

### PreviewItem

| Field | Type | Rules |
|---|---|---|
| `relativePath`, `itemType` | string | Required and match the source manifest. |
| `destinationPath` | item full name | Required resolved target. |
| `outcome` | enum | `CREATE`, `UPDATE`, `UNCHANGED`, `BLOCKED`. |
| `diff` | redacted structured diff | Secret values are always replaced with a fixed redaction marker; no encrypted secret payload included. |
| `warnings` | list | Missing/older plugins, missing credential IDs, unmatched labels, omitted inaccessible source items, or plugin/type incompatibility. |
| `sourceVersion` | digest/version token | Required for linked items; rechecked at apply or approval. |
| `destinationVersion` | digest or `ABSENT` | Required; apply revalidates to prevent overwriting changes made after preview. |

## Promotion Transaction

Durable coordination record for an all-or-nothing apply.

| Field | Type | Rules |
|---|---|---|
| `transactionId` | UUID | Required and unique. |
| `previewId`, `previewRevision` | reference/integer | Required immutable input. |
| `initiator` | Jenkins identity | Required, including automation identity when applicable. |
| `state` | enum | `PREPARING`, `COMMITTING`, `COMMITTED`, `ROLLING_BACK`, `ROLLED_BACK`, `RECOVERY_REQUIRED`. |
| `itemChanges` | ordered list | Destination path, prior existence/version, staged config reference, and recovery snapshot reference; excludes build/workspace data. |
| `startedAt`, `completedAt` | timestamps | `completedAt` required for terminal states. |
| `failure` | sanitized error record | Optional; no secret values or raw secret-bearing configuration. |

State transitions: `PREPARING -> COMMITTING -> COMMITTED`; any failure before commit moves through `ROLLING_BACK -> ROLLED_BACK`. If rollback cannot complete, set `RECOVERY_REQUIRED` and prevent further writes to affected paths until recovery succeeds. Startup recovery reconciles nonterminal transactions before promotion endpoints accept new applies.

## Promotion Request

Approval proposal for a protected folder and its descendants.

| Field | Type | Rules |
|---|---|---|
| `requestId` | UUID | Required and unique. |
| `protectedFolderPath` | item full name | Required; applies to imports targeting the folder or descendants. |
| `requester` | Jenkins identity | Required. |
| `sourceReference` | link/bundle reference | Required; linked source identity and item list remain bound to the request. |
| `itemPaths` | ordered list of relative paths | Required; approval cannot expand this list. |
| `previewId`, `previewRevision` | reference/integer | Required latest reviewed preview. |
| `state` | enum | `OPEN`, `APPROVED`, `REJECTED`, `EXPIRED`, `INVALIDATED`. |
| `createdAt`, `expiresAt`, `refreshedAt` | timestamps | `expiresAt` defaults to seven days; refresh updates preview and revision but not requester or original request age. |
| `approver`, `approvedAt` | identity/timestamp | Set only on successful approval by a different authorized user. |

State transitions: `OPEN -> APPROVED`, `OPEN -> REJECTED`, `OPEN -> EXPIRED`, or `OPEN -> INVALIDATED`. Requester cannot approve their own request. At approval, the destination rechecks source versions, permissions, protected-folder policy, destination versions, and the exact item list; changed source versions invalidate approval until refresh and re-review.

## Promotion History Entry

Immutable record associated with each created or updated item.

| Field | Type | Rules |
|---|---|---|
| `historyId` | UUID | Required. |
| `itemFullName` | Jenkins item full name | Required. |
| `transactionId` | reference | Required; history is written only after commit. |
| `importer` | Jenkins identity | Required signed-in/automation identity. |
| `sourceKind`, `sourceControllerId` | enum/string | Required provenance; use bundle ID/digest for uploaded bundles. |
| `manifestDigest`, `relativePath` | digest/string | Required. |
| `outcome` | enum | `CREATE` or `UPDATE`; unchanged entries do not create item-change history. |
| `previewedChanges` | redacted summary | Required; no secrets or encrypted secret payload. |
| `approver`, `approvedAt` | identity/timestamp | Optional unless approval applied the item. |
| `committedAt` | timestamp | Required. |

Users need read permission on the target item to view its history. The same committed item-change record supplies the promotion audit event (identity, item, source, manifest, transaction, and approval provenance).

## Global Promotion Settings

Jenkins global configuration with permission restricted to administrators.

| Field | Type | Default and validation |
|---|---|---|
| `maxBundleSizeBytes` | positive integer | 200 MiB; applied to upload and aggregate expanded content. |
| `stagingRetentionHours` | positive integer | 24 hours; expired staging payloads and orphaned recovery snapshots are cleaned after transaction recovery. |
| `requestExpiryDays` | positive integer | 7 days; open requests expire after this interval. |
| `remoteConnectTimeout` | duration | Bounded positive value; configured to avoid indefinite connection checks/pulls. |
| `remoteReadTimeout` | duration | Bounded positive value; remote response size remains separately limited by bundle settings. |

The first three fields and their defaults are specified by FR-015. Timeout fields are operational safeguards for remote link behavior and should be exposed only if repository configuration conventions support them cleanly.
