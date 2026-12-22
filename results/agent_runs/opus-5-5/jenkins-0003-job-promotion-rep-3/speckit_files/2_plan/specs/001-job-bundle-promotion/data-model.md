# Data Model: Job Bundles & Controller-to-Controller Promotion

**Feature**: `001-job-bundle-promotion` | **Date**: 2026-12-13

All persistent entities are stored with `XmlFile` (XStream2, `AtomicFileWriter`) unless stated otherwise. Paths are relative to `$JENKINS_HOME`. Any entity that holds secret material stores it only as ciphertext under a controller `ConfidentialKey` or encrypted to an identity key. The on-disk layout is:

```text
promotion/
├── jenkins.promotion.PromotionConfiguration.xml   # GlobalConfiguration
├── folders.xml                                    # FolderPromotionSettings map
├── trusted-controllers.xml                        # TrustedController list (source side)
├── served-pulls.log                               # ServedPullRecord lines (JSON-lines, rolling, capped)
├── statistics.xml                                 # PromotionStatistics
├── staging/<stagedId>/{bundle.zip, staged.xml, secrets.enc}
├── requests/<requestId>/{request.xml, bundle.zip, secrets.enc}
└── journals/<importId>.xml + journals/<importId>/backup/<n>.xml
<item rootDir>/promotion-history.xml               # PromotionHistory
```

Directories under `promotion/staging`, `promotion/requests` and `promotion/journals` are created owner-only (POSIX `rwx------` where supported).

---

## Bundle (file, not persisted by the controller except in staging or requests)

| Field | Type | Notes |
|---|---|---|
| manifest | `BundleManifest` | `manifest.json` |
| items | map relPath → `config.xml` bytes | `items/<relPath>/config.xml` |
| secrets | `SecretsEnvelope` (optional) | `secrets.json`; absent when no secrets are included |
| signature | bytes (optional) | `manifest.sig`; required for `PULL` / `HANDOFF` |
| bundleFingerprint | SHA-256 hex of the canonical `manifest.json` + sorted item digests | Identifies uploaded files in history ("uploaded file fingerprint") |

Validation rules are listed under R-03 in [research.md](./research.md). The format is defined in [contracts/bundle-format.md](./contracts/bundle-format.md).

## BundleManifest

| Field | Type | Validation |
|---|---|---|
| formatVersion | string `"1.0"` | Major must equal 1 |
| bundleId | UUID | |
| exportRoot | string | Full name of the exported item on the source (informational) |
| items[] | `ManifestItem` | Non-empty; unique `path`; parents listed before children |
| source.rootUrl | string | |
| source.fingerprint | string (SHA-256 colon hex) | |
| exportedBy | string (user id) or `"SYSTEM:<target fingerprint>"` for pulls | |
| exportedAt | ISO-8601 instant | |
| plugins[] | `{name, version}` | Collected from `plugin="…"` attributes |
| secretsMode | `NONE` / `PASSPHRASE` / `IDENTITY` | |
| recipientFingerprint | string | Required when `IDENTITY` |
| omittedCount | int | Number of nested items not visible to the exporter (no names) |

### ManifestItem

| Field | Type | Notes |
|---|---|---|
| path | relative path (`/`-separated) | Each segment passes `Jenkins.checkGoodName` |
| type | `FOLDER` / `JOB` | Plus `descriptorId` (class name) |
| secretsRedacted | boolean | `true` when the exporter lacked Item/Configure |
| secretIds[] | string | Placeholder IDs used in this item's `config.xml` |
| configSha256 | hex | Digest of the `config.xml` entry |

## SecretsEnvelope

| Field | Notes |
|---|---|
| mode | `PASSPHRASE` or `IDENTITY` |
| kdf | `{alg:"PBKDF2WithHmacSHA256", iterations ≥ 600000, salt(b64,16B)}` when `PASSPHRASE` |
| wrappedKey | RSA-OAEP-SHA256 ciphertext of the AES key when `IDENTITY` |
| cipher | `{alg:"AES-256-GCM", nonce(b64,12B)}` |
| aad | `"sha256(manifest.json)"` |
| ciphertext | b64 of the encrypted JSON object `{secretId: value}` |

## StagedImport

| Field | Type | Notes |
|---|---|---|
| id | UUID | Not guessable; it also appears in URLs, and every access re-checks the owner |
| owner | user id | Bound at staging (or at claim for hand-offs). Any other user gets 404 |
| destination | folder full name (`""` = root) | |
| origin | `UPLOAD` / `PULL` / `HANDOFF` | |
| sourceRef | `SourceRef` | Link name + fingerprint, or upload bundle fingerprint |
| preview | `Preview` | Rows + warnings, computed as the owner |
| targetConfigDigests | map fullName → SHA-256 | Used to detect concurrent changes at apply |
| createdAt, expiresAt | instant | expiresAt = createdAt + `stagingRetentionHours` |
| claimTokenHash | SHA-256 (optional) | Only for anonymous hand-offs that are not yet claimed |
| secrets | ciphertext | Under `CryptoConfidentialKey("jenkins.promotion.staging")` |

**Lifecycle**: `STAGED` → `APPLIED` (deleted) | `CONVERTED_TO_REQUEST` (moved) | `EXPIRED` (deleted).

## Preview / PreviewRow / PreviewWarning

| PreviewRow field | Notes |
|---|---|
| relPath, targetFullName | |
| action | `CREATE` / `UPDATE` / `UNCHANGED` / `BLOCKED` |
| blockedReason | `PERMISSION(permission id)`, `TYPE_CONFLICT`, `LOAD_FAILURE(msg)`, `INVALID_NAME`, `ROOT_REQUIRES_ADMIN`, `MULTIPLE_PROTECTED_FOLDERS` |
| secretsIncluded | `INCLUDED` / `REDACTED` (shown as "secrets not included") / `NONE` |
| secretChanges | count of changed secrets (computed from HMAC comparison) |
| diff | Computed lazily per row on view; masked |
| contentFingerprint | `ContentFingerprint` |
| warnings[] | `MISSING_PLUGIN(name)`, `OLDER_PLUGIN(name, have, want)`, `MISSING_CREDENTIAL(id)` / `CREDENTIALS_UNVERIFIABLE`, `LABEL_NO_MATCH(expr)` |

Preview-level fields: `protectedFolder` (nearest protected folder or null), and `applicable = no BLOCKED rows`.

## ContentFingerprint

`SHA-256( configSha256 ‖ HMAC-SHA256(HMACConfidentialKey("jenkins.promotion.content"), canonical sorted secret id=value pairs) )`, stored as hex. Two fingerprints are equal exactly when both the configuration and the secret values are equal.

## FolderPromotionSettings (target side, keyed by folder full name)

| Field | Type | Validation |
|---|---|---|
| protectedFolder | boolean | Changed only through `@POST` with Item/Configure on the folder; the change is logged to history |
| sources[] | `SourceLink` | Names unique per folder |

These settings are maintained across renames and moves (`ItemListener#onLocationChanged`) and removed on delete. They are never read from or written to a bundle.

## SourceLink

| Field | Type | Validation |
|---|---|---|
| name | string | `Jenkins.checkGoodName`-style; unique in folder |
| rootUrl | URL | `http`/`https` only; normalised with a trailing `/` |
| fingerprint | SHA-256 colon hex | Confirmed by the folder owner at add / re-confirm time |
| publicKey | base64 DER | |
| addedBy, addedAt, confirmedAt | | |
| status | `OK` / `IDENTITY_CHANGED` | Set to `IDENTITY_CHANGED` when a call returns a different key; pulls are refused until re-confirmed |

## TrustedController (source side)

| Field | Type | Validation |
|---|---|---|
| name | string | Unique |
| fingerprint, publicKey | | The pasted fingerprint must match the key fetched or pasted |
| sourceScopes[] | folder full names on this controller | ≥ 1; each must exist when accepted |
| targetScopes[] | folder full names on the target | ≥ 1; free text, normalised (no `..`, no leading `/`) |
| acceptedBy, acceptedAt | | Requires Overall/Administer |
| revoked | boolean | Revocation removes the entry; later calls are refused |

**Scope rule**: the requested item path P is in scope iff P equals, or is a descendant of, some `sourceScope`. The requested target folder T is in scope iff T equals, or is a descendant of, some `targetScope`.

## ServedPullRecord (source side, append-only, capped)

`{time, trustedControllerName, fingerprint, targetFolder, kind: BROWSE|PULL, items[], outcome}`. Only administrators can view it.

## PromotionRequest

| Field | Type | Notes |
|---|---|---|
| id | UUID | |
| protectedFolder | full name | Updated on rename |
| destination | folder full name | |
| origin, sourceRef | as `StagedImport` | |
| items[] | relPaths + `ContentFingerprint` each | The content the approval binds to |
| preview | `Preview` | As currently shown |
| requester | user id | |
| approver | user id (nullable) | |
| approvedFingerprints | map relPath → fingerprint | Snapshot shown to the approver |
| state | see below | |
| createdAt, approvedAt, expiresAt, lastTransitionAt | instant | expiresAt = createdAt + `requestExpiryDays` |
| failureReason | string (nullable) | |

**State transitions** (FR-034):

```text
open ──approve(by ≠ requester, Configure on folder, FR-011 ok)──▶ approved
approved ──(immediately)──▶ applying
applying ──success──▶ applied                 (terminal)
applying ──source content differs──▶ open     (approval cleared, preview replaced)
applying ──source unreachable / apply error──▶ failed
failed ──re-approve (same rules)──▶ approved
open ──refresh(by requester)──▶ open          (preview replaced, approval cleared)
open ──withdraw(by requester)──▶ withdrawn     (terminal)
open | failed ──now > expiresAt──▶ expired    (terminal)
any ──source link removed / trust revoked──▶ (apply refused → failed with reason)
```

Refresh is refused in `applying`. Approval is refused in every state except `open` and `failed`. Every transition is serialised per request and fires a `PromotionListener` event.

## PromotionHistoryEntry (per item, `promotion-history.xml`)

| Field | Visible with |
|---|---|
| time, kind (`IMPORT`, `PULL`, `HANDOFF`, `REQUEST_APPLIED`, `PROTECTION_CHANGED`), action (`CREATE`/`UPDATE`) | Item/Read |
| user (importer / applier), requester, approver | Item/Read |
| source (link name + fingerprint, or uploaded bundle fingerprint), outcome | Item/Read |
| manifest (JSON), diff (masked) | Item/ExtendedRead |

The history file is capped at the newest 500 entries per item. It moves and is deleted together with the item.

## PromotionConfiguration (global)

`maxBundleSizeMb` (default 200, min 1), `stagingRetentionHours` (24), `requestExpiryDays` (7), `additionalRedirectHosts` (list of host names, default empty). Only administrators can edit it.

## PromotionStatistics

Counters: `bundlesExported`, `importsCreatedItems`, `importsUpdatedItems`, `pullsServed`, `pullsPerformed`, `requestsOpened`, `requestsApproved`, `requestsExpired`, plus a `previewToApplyMillis` histogram with buckets 1s/10s/30s/1m/2m/5m/+∞.

## Relationships

- A folder has 0..1 `FolderPromotionSettings`, which holds 0..n `SourceLink`.
- A source controller has 0..n `TrustedController` entries, and the target controller is identified in them by fingerprint.
- A `StagedImport` references 0..1 `SourceLink` and becomes 0..1 `PromotionRequest`.
- A `PromotionRequest` belongs to exactly one protected folder.
- An applied import creates one `PromotionHistoryEntry` per created or updated item.
