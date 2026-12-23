# Data Model: Job Bundle Promotion

## ItemGroup Promotion Capability

Core-level contract implemented by mutable nested item groups that support promotion. It exposes child enumeration, supported item types, destination-native creation, container owner/permission checks, and persistence for folder-scoped settings. A folder provider can render its `PromotionAction` through normal Jenkins action extension points. Jenkins root uses instance-level configuration and does not require folder protection settings.

Validation: every path component is a valid Jenkins item name; paths are normalized relative paths with no empty, `.` or `..` components; each nested group must support the included item type; all source and destination permission checks run in the current authenticated context.

## Controller Identity

| Field | Meaning |
|---|---|
| `controllerId` | Stable random identity assigned to this Jenkins controller, independent of URL and display name. |
| `displayName` | Human-readable controller label shown during pairing. |
| `rootUrl` | Canonical Jenkins root URL, including configured context path. |
| `protocolVersion` | Supported promotion protocol versions. |
| `publicKeyFingerprint` | Fingerprint used to compare the peer during explicit trust establishment. |

Controller IDs are not authorization by themselves. Links require authenticated acceptance and TLS-validated communication.

## Source Controller Link

| Field | Meaning |
|---|---|
| `linkId` | Local opaque identifier. |
| `localContainerId` | Stable identity of the destination item group that owns the link. |
| `peerControllerId` | Paired source controller identity. |
| `peerRootUrl` | Source Jenkins root URL including context path. |
| `approvedSourceRoots` | Source item paths the source administrator authorized this destination to browse/export. |
| `credentialRef` | Reference to a peer credential stored via Jenkins confidential storage; secret bytes never appear in API output. |
| `createdBy`, `acceptedBy`, `createdAt`, `acceptedAt` | Pairing accountability. |
| `state` | `PENDING`, `ACTIVE`, or `REVOKED`. |

Only `ACTIVE` links can browse or export. `PENDING` and `REVOKED` links cannot transfer item content.

## Bundle and Bundle Manifest

The portable archive is a size-bounded, versioned ZIP. It contains a readable manifest, one normalized configuration entry for each included item, and a separate encrypted secret payload. File name/path validation prevents traversal and collisions.

| Manifest field | Meaning |
|---|---|
| `formatVersion` | Bundle schema version, required before parsing entries. |
| `bundleId` | Random identifier for audit and idempotency. |
| `sourceController` | Controller identity snapshot. |
| `exporter` | Source-side Jenkins user or approved link identity. |
| `exportedAt` | UTC export timestamp. |
| `items[]` | Relative path, item type ID, configuration entry, configuration digest, and whether the export is partial. |
| `pluginVersions[]` | Referenced plugin short name and source version. |
| `credentialIds[]` | Referenced credential IDs only; never credential values. |
| `secretEnvelope` | Algorithm/KDF format version, salt, nonce, and ciphertext entry metadata; never the passphrase or plaintext. |
| `integrity` | Digest over canonical manifest and non-secret entries. |

Secret values are converted to destination-local `Secret` values on import. Unknown or unsupported secret-bearing item fields are masked and reported rather than copied as readable text. A folder export may be marked partial if the user cannot inspect every nested item.

## Promotion Preview and Item Result

| Preview field | Meaning |
|---|---|
| `previewId` | Opaque staging identifier with configured retention/expiry. |
| `destinationContainerId` | Destination group reviewed by the caller. |
| `source` | Bundle ID or source-link identity. |
| `createdBy`, `createdAt`, `expiresAt` | Preview owner and lifetime. |
| `itemListDigest` | Digest of the selected normalized paths and item types. |
| `contentDigest` | Digest binding the reviewed content to the preview. |
| `items[]` | One item result for every included item. |

Each item result has path, item type, outcome (`CREATE`, `UPDATE`, `UNCHANGED`), redacted configuration differences, missing plugin findings, missing credential IDs, unmatched label expressions, and non-blocking compatibility warnings. Secret values and encrypted secret text are never included in diff output. A preview cannot be applied after its content or item-list digest changes or it expires.

## Promotion Request

| Field | Meaning |
|---|---|
| `requestId` | Random stable request identifier. |
| `destinationContainerId` | Protected destination container. |
| `sourceType` | `BUNDLE` or `LINKED_CONTROLLER`. |
| `sourceReference` | Bundle staging reference or source link and selected source paths. |
| `requesterId`, `requestedAt` | Authenticated identity and request time. |
| `itemListDigest`, `reviewDigest` | Exact approved list and reviewed configuration digest. |
| `preview` | Stored redacted preview results. |
| `approverId`, `approvedAt` | Present only after approval by a different authorized user. |
| `expiresAt` | Default seven days after opening, configurable instance-wide. |
| `state` | `OPEN`, `APPROVED`, `APPLYING`, `APPLIED`, or `EXPIRED`. |
| `lastFailure` | Safe, actionable failure summary without secrets. |

State transitions:

```text
OPEN ──approve──> APPROVED ──apply begins──> APPLYING ──commit──> APPLIED
  ├──expiry──────────────────────────────────────────────────────> EXPIRED
  └──source item list changed at approval/apply──> OPEN (approval cleared; review required)

APPLYING ──all changes rolled back after failure──> APPROVED
```

Only one state-changing operation may win for a request at a time. Approval by the requester is invalid. A linked request fetches the latest content for the same approved item list at apply time; a changed item list invalidates approval. A bundle request applies the encrypted reviewed snapshot. Expired requests cannot be refreshed for apply or approved.

## Promotion History Entry

One entry is appended for each created or updated item after a change set commits. It includes `entryId`, `transactionId`, stable item identity/current full name, operation, initiating identity, source controller or bundle ID, manifest digest, reviewed item result/diff, timestamp, and optional approver identity. Unchanged items do not create a history entry. Access requires read permission on the item. Rename/delete lifecycle updates or removes the history index without changing its audit contents.

## Promotion Settings and Metrics

Instance settings: `maximumBundleBytes` (default 200 MiB), `stagingRetention` (default 24 hours), and `requestExpiry` (default seven days). Folder-capable groups store their source links and protected flag through the promotion-container contract. A global link registry stores accepted peer identity and credential reference, never raw key material.

Metrics are counters/histograms, not item data: exports, imports by create/update, linked pulls, requests opened/approved/expired, and time from preview to application. Audit integrations receive a post-commit event containing identifiers and redacted summaries only.
