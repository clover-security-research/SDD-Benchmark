# Data Model: Job Bundles & Controller-to-Controller Promotion

**Feature**: `001-job-bundle-promotion` | **Date**: 2026-12-24
**Inputs**: [spec.md](spec.md) Key Entities and FR list; [research.md](research.md) decisions D-02..D-16.

Persistence is XML (`XmlFile`) or JSON inside the Jenkins home directory, as described per entity. Nothing stores a passphrase. Nothing stores plaintext secret values outside the item's own `config.xml`, which already holds `Secret`-encrypted values.

## Entities

### Bundle

A ZIP file (format in [contracts/bundle-format.md](contracts/bundle-format.md)).

| Field | Notes |
|-------|-------|
| `manifest.json` | Required. Describes everything else. |
| `items/<path>/config.xml` | One per job. Secret values are replaced by `{secret:<n>}` placeholders in the XML. |
| `items/<path>/folder.xml` | One per group, when the group's configuration is included. |
| `secrets.enc` | One encrypted envelope containing the ordered list of secret values (or "not exported" markers). |

Validation rules:
- Every manifest item path appears exactly once (spec Edge case: duplicate item).
- Every manifest item has a matching XML entry; no XML entry is missing from the manifest.
- Paths are relative, use `/`, contain no `..` segments, and are no longer than 255 characters per segment.
- Total uncompressed size is bounded during reading to prevent zip bombs (bounded by the upload limit times a fixed expansion ratio, set in `BundleLimits`).

### Manifest

| Field | Type | Notes |
|-------|------|-------|
| `formatVersion` | int | Starts at `1`. |
| `sourceAddress` | string | Source controller base URL. |
| `sourceFingerprint` | string | SHA-256 of source public key, hex groups. |
| `exporter` | string | Exporting user's id (not a secret). |
| `exportedAt` | ISO-8601 instant | |
| `items` | list of ManifestItem | |
| `plugins` | list of `{shortName, version}` | Versions the configs reference. |
| `envelope` | `passphrase` or `target` | Which envelope mode protects `secrets.enc`. |
| `secretsNotExported` | int | Count of secrets marked "not exported" (D-05). |
| `undecryptableSecrets` | int | Count of secrets the exporter could not decrypt (spec edge case). |

### ManifestItem

| Field | Notes |
|-------|-------|
| `path` | Relative path inside the bundle's folder, e.g. `payments/deploy`. |
| `type` | `job` or `group`. |
| `credentialRefs` | Credential IDs referenced by the configuration (IDs only, never values). |
| `labelExpressions` | Label expressions found in the configuration. |

### Envelope header (`secrets.enc` prefix)

| Field | Passphrase mode | Target mode |
|-------|-----------------|-------------|
| `mode` | `passphrase` | `target` |
| `kdf` | `PBKDF2WithHmacSHA256` | none |
| `iterations` | `600000` | none |
| `salt` | 16 random bytes | none |
| `wrappedKey` | none | RSA-OAEP(SHA-256) of the 256-bit data key |
| `targetFingerprint` | none | Fingerprint of the target public key used |
| `iv` | 12 random bytes | 12 random bytes |
| `tag` | 128-bit GCM tag | 128-bit GCM tag |

### ImportPreview (in-memory, never persisted)

| Field | Notes |
|-------|-------|
| `rows` | One per item: `create`, `update`, or `unchanged`. |
| `diffs` | Per update row: line diff with secret values masked. |
| `missingPlugins` | Warning list; does not block Apply. |
| `versionDifferences` | Warning list; does not block Apply. |
| `credentialIds` | Each ID with status `missing`, `present`, or `not verified` (D-10). |
| `labelWarnings` | Label expressions matching no target node. Does not block Apply. |
| `folderConfig` | `applied`, or `not applied, no updater` (D-09). |
| `bundleHash` | SHA-256 of the bundle bytes. Used for approval match (see PromotionRequest). |

### SourceLink

Stored in `promotion.xml` in the folder's directory.

| Field | Notes |
|-------|-------|
| `name` | Unique within the folder. |
| `address` | Source base URL. |
| `fingerprint` | Source public key fingerprint accepted by the folder owner. |
| `publicKey` | Source public key (PEM or DER base64). |
| `addedBy`, `addedAt` | |
| `lastTestedAt`, `lastTestStatus` | Written by "Test connection". |

Validation rules:
- `address` must be `http` or `https`.
- A link whose live fingerprint no longer matches `fingerprint` stops working (spec Edge case: changed identity). Pulls are refused and the target reports that the link must be checked. The stored trust is not replaced automatically.

### TrustedController

Stored on the source in `$JENKINS_HOME/promotion/trusted-controllers.xml`.

| Field | Notes |
|-------|-------|
| `id` | Random UUID. |
| `name` | Target name as entered by the acceptor. |
| `fingerprint` | Target public key fingerprint. |
| `publicKey` | Target public key, used for target-mode envelopes and signature checks. |
| `acceptedBy`, `acceptedAt` | Administrator who accepted and when. |

Validation rules: unique by fingerprint. Accepting requires `Jenkins.ADMINISTER` (FR-017).

### ProtectedFolderMark

A boolean `protected` in `promotion.xml` in the group's directory, plus `changedBy` and `changedAt`. Only users with `Item.CONFIGURE` on the group can change it.

### PromotionRequest

Stored as XML in `$JENKINS_HOME/promotion/requests/<id>.xml`.

| Field | Notes |
|-------|-------|
| `id` | UUID. |
| `destination` | Protected group full name. |
| `source` | Source link name, or `upload` for uploaded bundles. |
| `items` | Deduplicated list of item paths (spec Edge case: duplicate). |
| `requester`, `requestedAt` | |
| `state` | `open`, `approved`, `applying`, `applied`, `failed`, `expired` (FR-028). |
| `approver`, `approvedAt` | Set on approval. Must differ from `requester` (FR-024). |
| `approvedPreviewHash` | Hash of the preview shown at approval (FR-028). |
| `previewSnapshot` | The preview shown at approval, with secret values masked. |
| `expiresAt` | `requestedAt` plus the configured expiry (default 7 days, FR-026). |
| `failureReason` | Set on `failed`. |

State transitions:

```text
open --(approve by non-requester with CONFIGURE)--> approved
open --(expiresAt passed)--> expired
open --(refresh preview from source)--> open            (FR-027: never approves)
approved --(apply starts)--> applying
approved --(source content differs at apply)--> open    (FR-025: new preview, new approval)
approved --(expiresAt passed before apply)--> expired   (FR-026)
applying --(all items written)--> applied
applying --(any failure, rollback done)--> failed
```

Validation rules:
- Approve refused when `approver == requester` (spec Story 2, scenario 2).
- Approve refused when the request is not `open` or has expired.
- Re-pull during apply: a differing content hash returns the request to `open`.

### PromotionHistoryEntry

Stored in `promotion-history.xml` in the item's root directory, capped at 500 entries (D-15).

| Field | Notes |
|-------|-------|
| `appliedBy` | User id. |
| `source` | Source link name, or uploaded file name. |
| `manifestHash` | SHA-256 of `manifest.json`. |
| `changeSummary` | Preview diff summary (counts and changed line numbers). No secret values. |
| `action` | `create` or `update`. |
| `requestId`, `approvedBy` | Set for requests only (FR-029). |
| `at` | Apply time. |

### StagedBundle

File under `$JENKINS_HOME/bundles/staging/<id>.zip.enc`, with metadata `<id>.json` (uploader, size, envelope mode, created time, destination). Deleted after apply, on request expiry, or after 24 h (FR-031). Staged bundles are encrypted as received (D-16).

### BundleLimits (admin configuration)

| Setting | Default | Source |
|---------|---------|--------|
| Max bundle size | 200 MB | FR-031 |
| Staging retention | 24 h | FR-031 |
| Request expiry | 7 days | FR-031 |
| History cap per item | 500 entries | D-15 |

## Relationships

- A `SourceLink` belongs to one group. A group can have many links. Each link points to one source controller.
- A `TrustedController` lives on the source and is referenced by pulls from the target.
- A `PromotionRequest` names one protected destination group and one source (a link or an upload).
- A `PromotionHistoryEntry` belongs to one item and may reference one `PromotionRequest`.
- A `Bundle` produces one `ImportPreview` per target, and an import creates or updates items and writes history entries.

## Explicitly not modelled

- Build records, artifacts, workspaces (out of scope; never written).
- Credential values (never exported; only IDs in `ManifestItem.credentialRefs`).
- Agents, clouds, global configuration, global credential stores (FR-007).
