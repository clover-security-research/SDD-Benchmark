# Data Model

All persisted via `XmlFile` (atomic writes). Passphrases are never fields of any persisted class.

## Bundle (file, see contracts/bundle-format.md)
`manifest.json`, `items/**/config.xml`, `secrets.json` (encrypted). Not stored server-side except as staged temp file.

## Manifest
| Field | Notes |
|---|---|
| formatVersion | int, 1 |
| items[] | `{path, type, configSha256}`; path relative, normalised |
| sourceUrl, sourceFingerprint | root URL, instance-identity fingerprint |
| exportedBy, exportedAt | user id, ISO-8601 |
| plugins{} | short name → version, from referenced classes |
| secretsMode | `passphrase` \| `recipient` \| `none` |
| omitted[] | `{path, reason}` (not visible / secrets withheld) |

## SourceLink (per folder, `promotion.xml`)
`name` (unique per folder), `url`, `pinnedFingerprint`, `pinnedAt`, `pinnedBy`. Validation: http/https, host allowed by admin allow-list.

## ProtectedFlag (per folder, `promotion.xml`)
`protectedFolder: boolean`, `changedBy`, `changedAt`. Effective protection = flag on item or any ancestor.

## TrustedController (global, `jenkins.promotion/trusted.xml`)
`fingerprint` (id), `displayName`, `publicKey`, `scopes[]` (folder full names), `acceptedBy`, `acceptedAt`. Empty scope = nothing served. Delete = revoke.

## PullNonce (global, pruned after 10 min)
`targetFingerprint`, `nonce`, `seenAt`.

## StagedImport (`jenkins.promotion/staging/<id>/`)
`id`, `owner` (user id), `destination` (folder full name), `bundleFile`, `createdAt`, `sourceDescription`, `secretsMode`, preview snapshot. Rules: only `owner` may view/apply; deleted on apply or after retention. Secrets remain encrypted in the staged file; the passphrase is re-supplied at apply if needed.

## PreviewRow
`path`, `type`, `action` (CREATE | UPDATE | UNCHANGED | BLOCKED), `blockReason`, `maskedDiff`, `warnings[]`.
Warnings: MISSING_PLUGIN, OLDER_PLUGIN, MISSING_CREDENTIAL_ID, UNMATCHED_LABEL, SECRETS_BLANKED.

## PromotionRequest (`jenkins.promotion/requests/<id>.xml`)
| Field | Notes |
|---|---|
| id | UUID |
| destination | protected folder (or ancestor) full name |
| source | link name or uploaded-file digest |
| itemPaths[] | |
| requester, approver | user ids; approver ≠ requester |
| reviewedDigests{} | path → SHA-256 of config the approver saw |
| preview | masked rows |
| state | OPEN, APPROVED, APPLYING, APPLIED, FAILED, EXPIRED |
| createdAt, expiresAt, decidedAt, failureReason | |
State transitions: OPEN→APPROVED→APPLYING→APPLIED \| FAILED; OPEN→EXPIRED; APPLYING→OPEN when re-fetched digests differ (new preview, approval cleared); Refresh preview: OPEN→OPEN (approval cleared). Uploaded-bundle requests keep the bundle file until terminal state.

## PromotionHistoryEntry (per item, `promotion-history.xml`)
`time`, `importer`, `sourceLabel`, `action` (CREATE/UPDATE), `approver` (nullable), `manifestJson` and `diff` (visible only with Item/ExtendedRead), `requestId` (nullable).

## PromotionConfiguration (GlobalConfiguration)
`maxBundleSizeMb=200`, `stagingRetentionHours=24`, `requestExpiryDays=7`, `allowedSourceHosts` (empty = unrestricted).
