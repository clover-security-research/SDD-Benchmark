# Data Model: Job Bundles & Controller-to-Controller Promotion

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Entities come from the spec's Key Entities section. Persisted shapes are the files described in plan.md (Storage). Field names are the XML element or JSON key names used on disk.

## Bundle

A ZIP archive produced by export or by a source's pull. Format in [contracts/bundle-format.md](contracts/bundle-format.md).

| Attribute | Type | Notes |
|-----------|------|-------|
| `formatVersion` | integer | Starts at `1`. An importer refuses a higher major version |
| `source.address` | URL | Root address of the exporting controller. For a file export it is the exporter's address, and the source is recorded as the uploaded file identity |
| `source.fingerprint` | string | Identity fingerprint of the exporting controller (FR-001) |
| `exportedBy` | string | User ID, or the token's user (FR-034) |
| `exportedAt` | ISO-8601 string | UTC |
| `pluginVersions` | map name → version | Plugins referenced by the configurations (FR-001) |
| `protection` | `passphrase` or `target-key` | Mode of `secrets.enc` (R4, R5) |
| `kdf` | object | Only for `passphrase`: algorithm, iterations, salt (base64) |
| `wrappedKey` | string | Only for `target-key`: content key wrapped to the target fingerprint |
| `items` | list of Bundle Item references | Relative path and type for each item |
| `credentialReferences` | list of string | Credential IDs referenced by any item (FR-005). IDs only, never values |

**Validation**: Every item path is relative, contains no `..` segment and no absolute prefix. Item names follow Jenkins' rules for item names. The bundle's total uncompressed size must not exceed the configured maximum (FR-006).

## Bundle Item

One job or folder inside a bundle.

| Attribute | Type | Notes |
|-----------|------|-------|
| `relativePath` | string | Path below the import destination, e.g. `team/build/deploy` |
| `type` | `job` or `folder` | |
| `configuration` | XML text | Item `config.xml` with secret values replaced by `{bundle-secret:<n>}` placeholders |
| `secretCount` | integer | Number of placeholders in this configuration |

**Relationships**: A folder item's relative path is the prefix of every item inside it. Every item's parent folder must be in the bundle or already exist on the target.

**Preview result** (computed, not stored in the bundle): `action` is one of `create`, `update`, `unchanged`; plus `diff` (masked side-by-side, R8), `missingPlugins`, `unknownCredentialIds`, `unmatchedLabels`, `loadError`. Only `loadError` blocks apply (FR-011, Edge Cases).

## Secret Value (inside a bundle)

Not a separate persisted entity. It is one entry in `secrets.enc`, a JSON object mapping `<n>` to the plaintext value, encrypted as a whole (R4 or R5).

**Invariant**: Plaintext appears only inside the encrypted entry, never in `manifest.json`, `config.xml`, a preview, a history entry, or a log line (SC-004).

## Source Link

A named connection from a folder to a source controller. Stored in the folder's `bundle-settings.xml`.

| Attribute | Type | Notes |
|-----------|------|-------|
| `name` | string | Unique within the folder; shown in previews and history |
| `rootAddress` | URL | Source root address (FR-014) |
| `sourceFingerprint` | string | Source identity fingerprint, shown for comparison when the link is added |
| `sourcePublicKey` | PEM | Source's public key, from its identity page, used to verify handoff tokens (R14) |
| `status` | `pending`, `accepted`, `refused`, `removed` | Acceptance on the source is what makes pulls work (FR-016) |
| `createdBy` | string | Folder owner who added it |
| `createdAt` | timestamp | |

**Validation**: `rootAddress` must be HTTP or HTTPS. The identity fingerprint must match the one on the identity page at the time of acceptance (US8 scenario 1).

## Trusted Controller

A controller that a source has accepted to pull from it. Stored in the source's `$JENKINS_HOME/bundles/trusted-controllers.xml`.

| Attribute | Type | Notes |
|-----------|------|-------|
| `name` | string | |
| `fingerprint` | string | Target's identity fingerprint (FR-016) |
| `publicKey` | PEM | Target's identity public key. Used to verify pull signatures and to wrap content keys (R5) |
| `acceptedBy` | string | Administrator who accepted it (FR-033) |
| `acceptedAt` | timestamp | |
| `removedAt` | timestamp, nullable | Set when the source administrator removes the link; pulls are refused after this (US8 scenario 5) |

**Validation**: Accepting requires administrative rights on the source (FR-033). The accept screen states the trust scope in plain terms (Assumptions, trust scope).

## Protected Folder Mark

Part of the folder's `bundle-settings.xml`.

| Attribute | Type | Notes |
|-----------|------|-------|
| `protected` | boolean | Default `false` |
| `protectedBy` | string | User who set it (needs `Item.CONFIGURE`, FR-032) |
| `protectedAt` | timestamp | |

**Effect**: Imports and promotions into this folder, or any folder under it, create a Promotion Request instead of writing (FR-022). The mark is read at apply time (FR-028).

## Promotion Request

A pending or completed change into a protected folder.

| Attribute | Type | Notes |
|-----------|------|-------|
| `id` | string | Random, URL-safe. Unchanged by refresh (FR-026) |
| `destinationFolder` | string | Folder path on the target |
| `source` | object | `{type: link, name}` or `{type: upload, fileIdentity}` |
| `items` | list of relative paths | Requested items |
| `requester` | string | User who raised it (or the token's user) |
| `approver` | string, nullable | Set on approval; must differ from `requester` (FR-024) |
| `state` | `open`, `approved`, `applying`, `applied`, `failed`, `expired` | See state transitions below |
| `preview` | Preview record | Preview shown at request time (FR-023) |
| `approvedContentHash` | hex string, nullable | SHA-256 over canonical item configurations at approval (R16) |
| `createdAt`, `approvedAt`, `appliedAt`, `expiresAt` | timestamp | `expiresAt` = `createdAt` + request expiry (default 7 days) |
| `failureReason` | string, nullable | Human-readable, no secret values |

### State transitions

```text
                refresh preview (requester only)
                 ┌──────────────┐
                 ▼              │
   (create) → open ──approve──► approved ──apply──► applying ──┬──► applied
                 │                 │                          │
                 │                 │ content changed at apply │
                 │                 └──────► open (new preview)│
                 │                                            └──► failed
                 └──(not approved within expiry)──► expired
```

- `open → approved`: only by a user with `Item.CREATE` on the folder who is not the requester (FR-024). Records `approver`, `approvedAt`, `approvedContentHash`.
- `approved → applying`: apply re-checks rights of requester and approver, the protected state and the link's trust (FR-028). Any failure refuses the apply and leaves the state unchanged.
- `approved → open`: source content differs from `approvedContentHash` at apply. The request keeps its `id`, takes the new preview, and needs a fresh approval (FR-025).
- `applying → applied`: all items written (and history recorded, FR-029).
- `applying → failed`: source offline or an item cannot be written. Nothing is left written (FR-011, Edge Cases).
- `open|approved → expired`: `now > expiresAt` and not applied. An approved request is never applied after expiry (FR-027).
- `open` refresh: only by the requester (FR-026). Keeps `id` and `state`.

**Invariant**: A request reaches `applied` only through `approved → applying`, and only when `approver != requester`.

## Promotion History Entry

Recorded on each created or updated item (FR-029). Stored in the item's root directory under `promotion-history.xml`, and shown on the item's "Promotion history" page (FR-030).

| Attribute | Type | Notes |
|-----------|------|-------|
| `at` | timestamp | |
| `importedBy` | string | User, or token's user (FR-034) |
| `source` | string | Link name, or uploaded file identity |
| `action` | `create` or `update` | |
| `manifestRef` | string | Bundle ID and exporter fingerprint |
| `diff` | masked diff text | Secret values masked (R8) |
| `requestId`, `requestedBy`, `approvedBy` | string, nullable | Present for requests (FR-029) |

**Invariant**: `diff` never contains a plaintext secret (SC-004).

## Bundle Settings (instance-wide)

Stored in `$JENKINS_HOME/bundles/settings.xml`, edited through `BundleSettings` (FR-035).

| Attribute | Default | Notes |
|-----------|---------|-------|
| `maxBundleSizeBytes` | 200 MB | Checked before any content is written or returned (FR-006) |
| `stagingRetention` | 24 hours | FR-036 |
| `requestExpiry` | 7 days | FR-027 |

## Staging Record

Not a user-facing entity. A directory `$JENKINS_HOME/bundles/staging/<id>/` with the uploaded bundle, the parsed manifest and the computed preview. Deleted after apply, failure, or the retention period (FR-036), whichever is first (R11).

## Metrics

Stored in `$JENKINS_HOME/bundles/metrics.xml` (FR-037): counters for exports, imports (created and updated), pulls, and requests (opened, approved, expired), and the list of preview-to-apply durations from which the median is computed (R18).
