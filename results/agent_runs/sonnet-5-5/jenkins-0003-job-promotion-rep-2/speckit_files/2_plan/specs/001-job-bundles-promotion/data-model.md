# Data Model: Job Bundles & Promotion

Persistence is XStream XML via `XmlFile` under `$JENKINS_HOME` unless noted.

## Bundle (file, `.jbundle` ZIP) — not persisted except staged
- `manifest.json` → **Manifest**; `items/<relpath>/config.xml` (secrets replaced by `{{secret:N}}` placeholders); `secrets.json` → **SecretsEnvelope**.
- Validation: see FR-012 / research R13. Size ≤ `maxBundleSizeMb`.

## Manifest
| Field | Notes |
|---|---|
| formatVersion | integer, `1` |
| items[] | `{path, type (class name), secretsIncluded, skipped?}`; paths relative, `/`-separated |
| sourceUrl, sourceFingerprint | root URL and SHA-256 of identity key |
| exportedBy, exportedAt | user id, ISO-8601 |
| plugins[] | `{shortName, version}` referenced |
| secretsMode | `passphrase` \| `recipient` \| `none` |

## SecretsEnvelope
`kdf{alg,iterations,salt}` (passphrase mode) or `recipient{fingerprint, wrappedKey}`; `cipher{alg=AES-256-GCM, iv}`; `ciphertext` (JSON map placeholder → value per item path). Manifest hash bound as AAD.

## SourceLink (per folder, in `promotion.xml`)
name (unique per folder), rootUrl, fingerprint, publicKey, state (`PENDING_LOCAL_CONFIRM`, `AWAITING_REMOTE`, `ACTIVE`, `KEY_CHANGED`), confirmedBy, confirmedAt. Edit of URL resets state.

## FolderPromotionConfig (`<folder>/promotion.xml`)
`protectedFolder` boolean, `sources[]` SourceLink. Not part of bundles (FR-013). Changes recorded in history.

## TrustedController (global, `PromotionConfiguration`)
name, fingerprint (id), publicKey, acceptedBy, acceptedAt, exposedPaths[] (item full names; subtree semantics; empty = nothing). Revocation = removal.

## PromotionRequest (`promotion/requests/<id>/request.xml`)
id (UUID), folderFullName, sourceLinkName? (null = uploaded), uploadedFileName?, items[] `{path, action, configHash}`, requester, approver?, state, createdAt, approvedAt?, expiresAt, maskedPreview, failureReason?.
States: `OPEN → APPROVED → APPLYING → APPLIED | FAILED`; `OPEN/APPROVED → EXPIRED`; `APPROVED → OPEN` on re-pull mismatch or refresh. Staged bundle kept in the request dir until terminal state, then deleted.
Rules: approver ≠ requester; both permissions re-checked at apply; refresh clears approval.

## Preview / PreviewRow (transient, in staging session)
row: path, type, action (`CREATE|UPDATE|UNCHANGED|BLOCKED`), blockReason (`NOT_PERMITTED|TYPE_MISMATCH`), maskedDiff, warnings[] (`MISSING_PLUGIN`, `OLDER_PLUGIN`, `MISSING_CREDENTIAL`, `NO_MATCHING_NODE`). Staged under `promotion/staging/<token>/`, token bound to the creating user; purged after retention.

## NonceRecord (in memory, source side)
(targetFingerprint, nonce) retained for 10 minutes.

## PromotionHistoryEntry (`<item>/promotion-history.xml`, list)
timestamp, importer (user id), sourceKind (`UPLOAD|PULL|HANDOFF`), sourceDescription, approver?, manifest, maskedDiff, requestId?. Read gate: READ for entry, EXTENDED_READ for manifest/diff.

## PromotionConfiguration (global)
maxBundleSizeMb (200), stagingRetentionHours (24), requestExpiryDays (7), trustedControllers[].

## Pull audit (source) 
Append-only log `promotion/pull-audit.xml`-style records: controller, items, time, initiating user (sent in a signed header, recorded by the source for attribution, FR-020).
