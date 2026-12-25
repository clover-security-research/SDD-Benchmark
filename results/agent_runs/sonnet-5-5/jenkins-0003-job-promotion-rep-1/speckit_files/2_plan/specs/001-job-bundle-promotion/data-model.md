# Data Model: Job Bundles & Promotion

Persistence is file-based (`XmlFile`/XStream, JSON for the bundle manifest). Package: `jenkins.promotion`. Secrets never appear in any record below; "masked" means `••••`.

## Bundle (file, `.jbundle`)
ZIP archive; see [contracts/bundle-format.md](contracts/bundle-format.md).
- `manifest.json` → **Manifest**
- `items/<relative path>/config.xml` (secrets as `{jbundle-secret:N}` markers or empty when omitted)
- `secrets.enc` (optional)

## Manifest
| Field | Notes |
|---|---|
| `formatVersion` | int, starts at 1; reader rejects unknown major |
| `sourceUrl`, `sourceFingerprint` | claimed origin; *unverified* for uploads/handoffs, verified for pulls |
| `exportedBy`, `exportedAt` | user id, ISO-8601 UTC |
| `items[]` | `{path, type (class name), configSha256, secretsOmitted:boolean}`; folder entries precede children |
| `plugins[]` | `{shortName, version}` referenced by the configs |
| `secrets` | `{mode: "passphrase"|"recipient", count}` or absent |

Validation: every `items[]` path has exactly one `config.xml` and vice versa; paths are relative, normalised, no `..`, no absolute, no empty segment, each segment passes `Jenkins.checkGoodName`; no duplicates (case-insensitive on case-insensitive id strategy); type must be a loadable `TopLevelItem` class name; sizes within limits.

## StagedBundle
`$JENKINS_HOME/promotion/staging/<id>/{bundle.jbundle|items/, meta.xml}`
- `id` (random 128-bit hex), `owner` (user id), `createdAt`, `origin` (`UPLOAD|PULL|HANDOFF`), `sourceLinkName?`, `destination` (item full name), `bundleSha256`, `passphraseRequired`.
- Visible only to `owner` (and approvers when attached to a request). Deleted after apply/reject or after retention.
- Handoff holding area (unauthenticated arrival): `{token (256-bit), expiresAt (10 min), bytes}`; claimed once by first authenticated user, then becomes a StagedBundle.

## Preview (transient, derived; persisted inside request/history as masked text)
- `rows[]`: `ItemPlan{path, type, action: CREATE|UPDATE|UNCHANGED|BLOCKED, diff (masked), permission: OK|DENIED(reason), conflict?: TYPE_MISMATCH, observedTargetSha256}`
- `warnings[]`: `{kind: MISSING_PLUGIN|PLUGIN_VERSION|MISSING_CREDENTIAL|LABEL_NO_NODE|SECRETS_OMITTED|INCOMPLETE_EXPORT, itemPath, detail}`
- `canApply` = no `BLOCKED`/`DENIED` rows and bundle decrypted.
- `revision` (int) increments on every recompute; approvals reference it.

## SourceLink (on a folder; `<folder>/promotion-settings.xml`)
| Field | Rules |
|---|---|
| `name` | unique within folder, `[A-Za-z0-9._-]+` |
| `rootUrl` | http/https only, normalised with trailing slash |
| `fingerprint` | SHA-256 hex of source public key, captured at add time, replaced only by explicit owner action |
| `publicKey` | X.509 DER, base64 |
| `lastCheck` | `{time, status, diagnosis}` |
Changing `rootUrl` forces a new identity read and resets acceptance expectations.

## ProtectedFlag (same file)
`protectedFolder: boolean`. Effective protection = any ancestor-or-self flag true. Never exported, never changed by import (FR-007/D5).

## TrustedController (source side; `$JENKINS_HOME/promotion/trusted-controllers.xml`)
`{id, displayName, fingerprint (of the target), publicKey, scopes[] (item full names/prefixes, non-empty to be usable), acceptedBy, acceptedAt, revokedBy?, revokedAt?}`. Empty scopes = accepted but serves nothing. Accept/revoke produce `SecurityListener`-style log lines and audit entries.

## PromotionRequest (`$JENKINS_HOME/promotion/requests/<id>/request.xml`)
| Field | Notes |
|---|---|
| `id`, `createdAt`, `expiresAt` | expiry default 7 d |
| `destination` | protected folder full name (nearest protected ancestor recorded separately as `protectedRoot`) |
| `requester` | user id |
| `origin` | `UPLOAD` or `LINK(name)`; linked also stores requested item paths |
| `stagedBundleId` | upload requests only (kept until terminal state) |
| `state` | `OPEN, APPROVED, APPLYING, APPLIED, FAILED, EXPIRED` |
| `previewRevision`, `previewText` (masked) | what an approver sees |
| `approvedBy?`, `approvedAt?`, `approvedRevision?`, `approvedDigest?` | digest per research R13 |
| `failureReason?` | |

State transitions (all under per-request lock, compare-and-set on `previewRevision`):
```
OPEN --approve(user != requester, Configure on protectedRoot, revision matches)--> APPROVED
APPROVED --apply start--> APPLYING
APPLYING --digest matches & write ok--> APPLIED
APPLYING --digest differs--> OPEN (new preview, approval cleared, revision+1)
APPLYING --requester lost rights / write error (after rollback)--> FAILED
OPEN|APPROVED --refresh (linked only)--> OPEN (approval cleared, revision+1)
OPEN|APPROVED --now > expiresAt--> EXPIRED
```
`APPLIED`, `FAILED`, `EXPIRED` are terminal. A restart finding `APPLYING` marks the request `FAILED` ("interrupted") after verifying/rolling back via the apply marker.

## PromotionHistoryEntry (`<item>/promotion-history/<epochMillis>-<n>.xml`)
`{id, itemPath, action: CREATED|UPDATED, importedBy, approver?, origin (UPLOAD file name+sha256 | LINK name+url | HANDOFF), manifest (JSON text, no secrets), diffMasked, requestId?, time}`. Only created/updated items get entries (unchanged: none). Readable with `Item.READ`.

## PromotionConfiguration (GlobalConfiguration, `jenkins.promotion.PromotionConfiguration.xml`)
`maxBundleBytes` (200 MiB), `stagingRetentionHours` (24), `requestExpiryDays` (7). Validation: positive; max bundle upper-bounded at 2 GiB.

## Relationships
Folder 1—* SourceLink; Folder 1—0..1 ProtectedFlag; Folder(protected ancestor) 1—* PromotionRequest; PromotionRequest 0..1—1 StagedBundle; Item 1—* PromotionHistoryEntry; Controller 1—* TrustedController (source side).
