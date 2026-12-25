# Data Model: Job Bundles & Controller-to-Controller Promotion

**Feature**: 001-job-bundle-promotion | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Entities come from the spec's *Key Entities* section. Storage locations are decided in [research.md](research.md) R10. Field names are the logical names used in the XML and JSON forms; the wire and file formats are defined in [contracts/](contracts/).

## Entities

### Bundle

A single archive file (see [contracts/bundle-format.md](contracts/bundle-format.md)).

| Attribute | Type | Notes |
|---|---|---|
| `formatVersion` | integer | Starts at `1`. Import refuses an unknown major version. |
| `manifest` | Manifest | Parsed from `manifest.json`. |
| `items` | list of BundleItem | Ordered by path, parents before children. |
| `secrets` | list of BundleSecret | Encrypted; decrypted only with the passphrase, or with the target's key for a pull. |
| `sizeBytes` | long | Checked against the configured maximum (default 200 MB). |

**Validation**: the verifier entry must decrypt (FR-011); every item path must be relative, must not contain `..` or absolute segments, and must be unique (zip-slip protection); every placeholder in an item configuration must refer to an existing secret entry.

### Manifest

| Attribute | Type | Notes |
|---|---|---|
| `items` | list of {`path`, `type`} | `type` is `job` or `folder` (FR-002). |
| `sourceAddress` | string | Root URL of the exporting controller. Empty for an uploaded export with no known address. |
| `sourceFingerprint` | string | Identity fingerprint of the exporting controller (FR-002). |
| `exportedBy` | string | Exporting user ID (or API token user). |
| `exportedAt` | instant | UTC. |
| `pluginVersions` | map name -> version | Plugins referenced by the configurations (FR-002). |
| `kdf` | {`algorithm`, `iterations`, `salt`} | Present for passphrase bundles. |
| `encryption` | {`mode`: `passphrase` or `pull`, `wrappedKey`?} | `wrappedKey` only for pulled bundles (R8). |

### BundleItem

| Attribute | Type | Notes |
|---|---|---|
| `path` | string | Relative to the import target folder, `/`-separated. |
| `type` | enum `job`, `folder` | FR-001. |
| `configXml` | string | Configuration with secret values replaced by `{bundle-secret:n}` placeholders (R4). |

**Invariant**: a folder's configuration applies only to that folder's own settings (FR-014); nested items are separate BundleItems.

### BundleSecret

| Attribute | Type | Notes |
|---|---|---|
| `index` | integer | Matches the placeholder `{bundle-secret:n}`. |
| `ciphertext` | bytes | AES-256-GCM output, `nonce || ciphertext || tag`. |

Plaintext is never stored in a bundle and never shown in a preview (FR-009: values are masked).

### Preview

A computed, non-persisted result, staged as a record for the apply step (R5).

| Attribute | Type | Notes |
|---|---|---|
| `previewId` | string | Random, URL-safe. Expires after the staging retention (24 h). |
| `targetFolder` | string | Full name of the target folder; empty for the root. |
| `rows` | list of PreviewRow | One per item (FR-009). |
| `warnings` | list of PreviewWarning | Missing plugins, version differences, label expressions, missing credential IDs (FR-019, FR-006). |
| `protectedTarget` | boolean | True if the import would create a promotion request (FR-035). |
| `observedHashes` | map path -> SHA-256 | Target `config.xml` hashes at preview time (R5). |

### PreviewRow

| Attribute | Type | Notes |
|---|---|---|
| `path` | string | Full item path on the target. |
| `action` | enum `create`, `update`, `unchanged` | FR-009. |
| `diff` | list of {`line`, `before`, `after`} | Side by side. Secret values replaced with `********` (FR-009). |

### PreviewWarning

| Attribute | Type | Notes |
|---|---|---|
| `kind` | enum `missingPlugin`, `pluginVersion`, `labelNoNode`, `missingCredential` | |
| `path` | string | The item that references it. |
| `detail` | string | Plugin name and version, label expression, or credential ID. |

### SourceLink

A named connection from a folder to another controller (spec: *Source Link*). Stored per folder (R10).

| Attribute | Type | Notes |
|---|---|---|
| `name` | string | Unique within the folder. |
| `folder` | string | Full name of the folder that owns the link. |
| `address` | string | Source root URL as entered; redirects are followed and the final URL is stored. |
| `fingerprint` | string | Source's fingerprint, fetched from its identity endpoint. |
| `publicKey` | PEM string | Source's public key, used to wrap secrets for pulls where needed and to verify responses. |
| `state` | enum `pending`, `accepted` | A link is usable only in `accepted` (FR-022). |
| `createdBy` | string | User who added it. |
| `acceptedAt` | instant? | Set when the source administrator accepts (on the source, see TrustedController). |

**State transitions**: `(none) -> pending` on add; `pending -> accepted` when the source administrator accepts the target and the target's own record is refreshed (a connection test succeeds with the accepted status); `accepted -> pending` if the source reports the target untrusted. There is no separate revocation workflow (spec Assumptions).

### TrustedController

Stored on the source (spec: *Trusted Controller*).

| Attribute | Type | Notes |
|---|---|---|
| `name` | string | Label chosen by the accepting administrator. |
| `fingerprint` | string | Target's fingerprint. |
| `publicKey` | PEM string | Target's public key. |
| `allowedPrefixes` | list of string | Item paths or folder prefixes the target may browse and pull. Empty allows nothing (see controller-protocol.md). |
| `acceptedBy` | string | Must be a full administrator (FR-031). |
| `acceptedAt` | instant | |

### ProtectedFolderMark

| Attribute | Type | Notes |
|---|---|---|
| `folder` | string | Full name. Covers the folder and everything inside it (FR-035). |
| `markedBy` | string | |
| `markedAt` | instant | |

**Invariant**: keys are updated by an `ItemListener` on rename and delete, so a mark never refers to a missing folder.

### PromotionRequest

| Attribute | Type | Notes |
|---|---|---|
| `id` | string | Random. |
| `targetFolder` | string | Protected folder or a folder inside one. |
| `source` | {`kind`: `link` or `upload`, `linkName`?, `stagedBundle`} | |
| `items` | list of string | Relative paths. Approval is tied to this list (FR-038). |
| `requester` | string | |
| `approver` | string? | |
| `state` | enum (see below) | |
| `createdAt` | instant | |
| `approvedAt` | instant? | |
| `expiresAt` | instant | `createdAt` + 7 days by default (FR-040). |
| `preview` | Preview | The preview shown when the request was made. Refreshed by FR-039. |
| `approvedItemListHash` | SHA-256 | Hash of `items` at approval time; apply refuses if it no longer matches (FR-038). |

**State machine**:

```text
open --approve(by non-requester with CONFIGURE)--> approved
open --expiresAt passed--> expired
approved --apply starts--> applying
approved --item list changed--> open (re-approval required; FR-038)
applying --all items written--> applied
applying --any item fails / source unreachable--> failed   (no partial change, FR-016, FR-041)
```

`applied`, `failed` and `expired` are terminal. An `expired` request cannot be applied (FR-040).

**Validation**: the requester cannot approve (User Story 5, scenario 3); approver needs `Item.CONFIGURE` on the protected folder.

### PromotionHistoryEntry

Stored per item in `promotion-history.xml` under the item's root directory (R10).

| Attribute | Type | Notes |
|---|---|---|
| `user` | string | Signed-in user or API token user (FR-033). |
| `sourceKind` | enum `upload`, `link` | |
| `sourceRef` | string | Uploaded file name, or link name plus address. |
| `manifestSummary` | string | Source address, fingerprint, export time. |
| `differences` | list of PreviewRow.diff | Snapshot of the applied differences. |
| `approver` | string? | For requests (FR-042). |
| `time` | instant | |
| `action` | enum `create`, `update` | |

**Visibility**: readable only to users with `Item.READ` on the item (FR-043).

## Relationships

- A Bundle contains many BundleItems and BundleSecrets; each BundleItem may refer to several BundleSecrets through placeholders.
- A Preview is produced from one Bundle and one target folder, and has many PreviewRows and PreviewWarnings.
- A SourceLink belongs to one folder and is paired with one TrustedController on the source.
- A PromotionRequest holds one Preview and optionally one SourceLink (or a staged upload).
- A PromotionHistoryEntry belongs to one item and is created by an apply; an apply that creates a request produces no history entry until the request is applied.
