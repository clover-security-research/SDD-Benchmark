# Data Model: Job Bundles and Controller Promotion

This model describes the persisted and staged data used by the design. Jenkins item configurations continue to use their native XML/XStream format; this feature stores transfer metadata and does not create a second source of truth for job configuration.

## Bundle

A portable or staged transfer package containing selected item configurations and provenance.

| Field | Type | Rules |
|---|---|---|
| `schemaVersion` | integer | Required, positive, supported by the receiving controller. |
| `bundleId` | UUID | Required and unique for a generated bundle. |
| `sourceController` | ControllerIdentity | Required: controller URL (when known), instance identity fingerprint, and Jenkins version. |
| `exportedBy` | string | Required authenticated user or automation identity; no credentials or tokens. |
| `exportedAt` | instant | Required UTC timestamp. |
| `partial` | boolean | True when source access omitted one or more nested items. |
| `items` | list of BundleItem | Non-empty; relative paths are unique, normalized, and cannot escape the bundle root. |
| `pluginReferences` | list of PluginReference | Plugin short name and source version for referenced configuration types. |
| `secretProtection` | SecretProtection | `PASSPHRASE`, `DESTINATION_IDENTITY`, or `NONE`; `NONE` is permitted only when there are no portable secret values. |
| `manifestDigest` | string | Digest of canonical manifest content and item payload digests, excluding this digest field itself; used in history and integrity checks. |

The file representation is a ZIP with `manifest.json` and one XML configuration payload per item. Archive entry names are derived from normalized relative paths and validated against traversal, duplicate names, excessive entry count, compressed size, and expanded size limits.

## BundleItem

| Field | Type | Rules |
|---|---|---|
| `relativePath` | string | Required slash-separated path relative to import target; reject absolute paths, `..`, empty segments, and controller context syntax. |
| `itemType` | string | Required Jenkins item type/descriptor identifier; destination must resolve a compatible item type. |
| `configEntry` | string | Required bundle entry name for sanitized XML configuration. |
| `configDigest` | string | Required digest of the exact staged payload. |
| `secretEnvelopes` | list of SecretEnvelope | Empty when the item has no portable secrets; values are never in cleartext in the ZIP. |
| `pluginReferences` | list of PluginReference | References attributed to this item for precise preview warnings. |

## SecretEnvelope

| Field | Type | Rules |
|---|---|---|
| `fieldPath` | string | Required stable XML/model location; must not include a secret value. |
| `algorithm` | string | Required supported versioned authenticated-encryption suite identifier; initial suite is `AES/GCM/NoPadding` with a 128-bit tag. |
| `nonce` | base64 | Required 12-byte nonce, unique for the bundle content key. |
| `ciphertext` | base64 | Required authenticated ciphertext; never copied from controller-local `Secret` ciphertext. |
| `associatedData` | object | Bundle ID, item relative path, and field path are authenticated with the envelope; they are not secret. |
| `keyWrap` | object | For file bundles, identifies PBKDF2-HMAC-SHA-256, a random salt of at least 128 bits, bounded iteration count, and the AES-GCM-wrapped content key. For linked transfer, identifies the recipient instance fingerprint, RSA-OAEP-SHA-256 parameters, and wrapped content key. |

## ControllerIdentity and ControllerLink

`ControllerIdentity` contains the remote instance public-key fingerprint, observed controller URL, context path, and Jenkins version. A fingerprint is the identity key; URL changes do not silently replace it.

`ControllerLink` is scoped to a destination folder and has:

| Field | Type | Rules |
|---|---|---|
| `linkId` | UUID | Unique within the folder. |
| `name` | string | Required, non-empty, unique within the folder. |
| `sourceUrl` | URI | Required HTTPS base URL, including context path when configured. |
| `identityFingerprint` | string | Required and explicitly verified by a folder owner. |
| `lastVerifiedAt` | instant | Updated after successful identity/connection check. |
| `connectionState` | enum | `UNVERIFIED`, `VERIFIED`, `UNAVAILABLE`, `IDENTITY_CHANGED`. |

Reject non-HTTPS links by default except loopback/test environments. On connection checks, follow normal controller redirects and report final status, content type, and a bounded response excerpt; do not treat a login page or authentication gateway as a verified identity response.

`TrustedController` is global to a source controller and records a remote fingerprint, public key, administrator who accepted it, and acceptance time. Trust is revocable. A linked pull is accepted only when the remote fingerprint remains trusted and the signed request timestamp and one-time nonce pass validation.

## PromotionPreview

An immutable staged view of one proposed apply.

| Field | Type | Rules |
|---|---|---|
| `previewId` | UUID | Opaque, unguessable identifier. |
| `createdAt`, `expiresAt` | instant | Default lifetime is 24 hours, bounded by staging retention. |
| `actor` | string | Authenticated destination user or automation identity. |
| `source` | ControllerIdentity or bundle identity | Required provenance. |
| `targetItemId` | string | Destination folder identity. |
| `selectedPaths` | list of string | Exact normalized path/type set shown to the reviewer. |
| `items` | list of PreviewItem | One result for each selected path. |
| `sourceDigest` | string | Digest of staged source content. |
| `targetFingerprints` | map of path to digest/absence | Used to reject stale target state. |
| `warnings` | list of PreviewWarning | Missing plugins, credentials, labels, and partial export notices. |
| `state` | enum | `READY`, `BLOCKED`, `APPLIED`, `EXPIRED`, or `STALE`. |

`PreviewItem` has `relativePath`, `itemType`, action (`CREATE`, `UPDATE`, `UNCHANGED`, `CONFLICT`), field-level differences, and warnings. A field-level difference may show old/new values only after secret-aware masking. `CONFLICT` includes a type/path conflict reason and cannot be applied until the user selects a valid resolution.

## PromotionRequest

A review record created when an import targets a protected folder or descendant.

| Field | Type | Rules |
|---|---|---|
| `requestId` | UUID | Unique and opaque. |
| `requester` | string | Required authenticated destination identity. |
| `approver` | string | Empty until approved; must differ from requester. |
| `targetFolderId` | string | Required protected folder identity. |
| `source` | ControllerIdentity or bundle identity | Required. |
| `approvedItemSet` | list of path/type | Exact set reviewed; changing the set requires renewed review. |
| `previewId` | UUID | Current preview; requester refresh replaces this reference rather than creating another request. |
| `createdAt`, `expiresAt` | instant | Expiry defaults to seven days; administrator may choose less but not more. |
| `state` | enum | `OPEN`, `APPROVED`, `DENIED`, `EXPIRED`, `APPLYING`, `APPLIED`, `FAILED`. |
| `failureReason` | string | Optional bounded, redacted diagnostic; no secret data. |

Allowed transitions: `OPEN -> APPROVED -> APPLYING -> APPLIED`; `OPEN -> DENIED`; `OPEN -> EXPIRED`; and `APPROVED/APPLYING -> FAILED` on a failed apply. A stale linked item list returns the request to a review-required state or fails closed with a refreshed preview; it never applies changed content under the old approval.

## PromotionHistoryEntry

An item-level append-only record written after commit.

| Field | Type | Rules |
|---|---|---|
| `entryId` | UUID | Unique. |
| `itemPath` | string | Destination item path at commit time. |
| `appliedAt` | instant | Required UTC timestamp. |
| `actor` | string | Required authenticated user/automation identity. |
| `requester`, `approver` | string | Optional for protected-folder workflow; approver differs from requester. |
| `source` | ControllerIdentity or bundle identity | Required origin. |
| `manifestDigest` | string | Required provenance digest. |
| `action` | enum | `CREATE` or `UPDATE`; unchanged items do not generate an applied history entry. |
| `changes` | list of redacted field differences | Required; secret values are represented by a fixed mask. |
| `transactionId` | UUID | Required shared identifier for every item changed in one atomic apply. |

Denied, expired, stale, or failed requests do not create applied item history. Access to history requires `Item.READ` on the item.

## PromotionSettings and Statistics

Global settings include `maximumBundleBytes` (default 200 MB), `stagingRetention` (default 24 hours), and `requestExpiry` (default seven days, configurable only to a value no greater than seven days). The statistics model exposes counters for exports; import creates and updates; linked pulls; requests opened, approved, and expired; and preview-to-apply duration. Counters and audit callbacks contain identifiers and redacted outcomes only.
