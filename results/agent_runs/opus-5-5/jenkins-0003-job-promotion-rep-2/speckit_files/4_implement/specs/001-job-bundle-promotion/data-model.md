# Data Model: Job Bundles & Controller-to-Controller Promotion

**Feature**: `001-job-bundle-promotion` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md)

All persisted entities are XStream-serialised files under `$JENKINS_HOME` (see [research.md](./research.md) R-08, R-09)
except the bundle itself (ZIP, see [contracts/bundle-format.md](./contracts/bundle-format.md)). "Path" always means an
item full name relative to a folder, `/`-separated, each segment a valid Jenkins item name
(`Jenkins.checkGoodName`), never `.`/`..`, never empty, never starting with `/`.

## Bundle (file)

| Field | Type | Notes |
|-------|------|-------|
| entries | ZIP entries | exactly the set implied by `manifest.items` + fixed files; extras ⇒ reject |
| manifest | `BundleManifest` | see below |
| secretsHeader | `SecretsHeader` | scheme + parameters |
| secrets | encrypted JSON `{sid: value}` | AES-256-GCM |
| integrity | `BundleIntegrity` | entry digests + HMAC or signature |
| contentFingerprint | derived (R-07) | not stored in bundle; computed on the controller that reads it |

**Validation** (FR-014, edge cases): file size ≤ `maxBundleSizeMb`; ≤ 50,000 entries; total unpacked ≤ 2 GB; per entry
ratio ≤ 100 and config ≤ 20 MB; no entry name containing `\`, `..`, leading `/`, drive letters, NUL; no symlink/
directory-only entries other than implied; no duplicate entry names; every manifest path valid and unique
(case-insensitive duplicates rejected too, for case-insensitive filesystems); every parent path of an item is itself in
the bundle or is the bundle root; integrity verified before anything is staged. Any failure rejects the whole bundle.

## BundleManifest

| Field | Type | Rules |
|-------|------|-------|
| formatVersion | int | `1`; higher ⇒ "bundle made by a newer Jenkins" |
| rootPath | string | full name of the exported item on the source (informational) |
| items[] | `ManifestItem` | sorted parent-first, then by path |
| source.rootUrl | string | source `Jenkins.getRootUrl()` |
| source.identityFingerprint | string | SHA-256 hex of source public key, `null` if unavailable |
| source.jenkinsVersion | string | |
| exportedBy | string | user id (or `SYSTEM:<target fingerprint>` for pulls) |
| exportedAt | ISO-8601 UTC | |
| plugins[] | `{name, version}` | union of `plugin="…@…"` attributes in item configs |
| omittedSecrets[] | `{path, sid, elementPath}` | secrets left out per D1 |
| secretCount | int | number of included secrets |

**ManifestItem**: `path` (relative path, first segment = exported item name), `kind` (`JOB` \| `FOLDER`), `type`
(XML root element / class name, e.g. `hudson.model.FreeStyleProject`), `sha256` (of the entry), `secretIds[]`.

## SecretsHeader

| Field | Type | Notes |
|-------|------|-------|
| scheme | enum | `pbkdf2-sha256+aes-256-gcm` \| `rsa-oaep-sha256+aes-256-gcm` \| `none` (no secrets) |
| kdfIterations | int | ≥ 600,000 (passphrase scheme) |
| salt | base64 (16 B) | passphrase scheme |
| iv | base64 (12 B) | |
| wrappedKey | base64 | identity scheme |
| recipientFingerprint | string | identity scheme; must equal the reading controller's fingerprint |

## StagedImport (`$JENKINS_HOME/promotion/staging/<id>/staged.xml`)

| Field | Type | Rules |
|-------|------|-------|
| id | UUID string | random, not guessable |
| owner | user id | only this user can view/apply/discard (others get 404) |
| destination | full name of item group (`""` = root) | must exist at apply time |
| origin | `Origin` | `UPLOAD{fileSha256, fileName}` \| `PULL{sourceLinkName, sourceFingerprint, items[]}` \| `HANDOFF{sourceFingerprint, ticketId}` |
| manifest | `BundleManifest` | |
| contentFingerprint | string | R-07 |
| secrets | map sid → `Secret` | re-encrypted with the controller key; passphrase never stored |
| preview | `Preview` | computed at staging; recomputed on view if any target hash changed |
| createdAt / expiresAt | instant | `expiresAt = createdAt + stagingRetentionHours` |

Lifecycle: `STAGED → APPLIED` (deleted) \| `CONVERTED_TO_REQUEST` (payload moved to request) \| `DISCARDED` \|
`EXPIRED` (deleted by `PromotionMaintenance`).

## Preview / PreviewRow / PreviewWarning

**Preview**: `rows[]`, `warnings[]`, `applicable` (bool = no row with `canApply=false` and no `CONFLICT`),
`protectedFolder` (full name or null → whether Apply becomes "Create request"), `targetHashes` (path → SHA-256 of the
current target `config.xml` at preview time, for staleness checks).

**PreviewRow**: `path`, `targetFullName`, `kind`, `action` (`CREATE` \| `UPDATE` \| `UNCHANGED` \| `CONFLICT`),
`canApply` (bool), `reason` (localised key: `noCreatePermission`, `noConfigurePermission`, `kindMismatch`,
`nameTaken`, `invalidName`), `diff` (`ConfigDiff`, secrets masked), `secretSummary` (`added`, `updated`, `removed`,
`omittedKeptFromExisting`, `omittedWillBeEmpty`).

**PreviewWarning**: `type` (`MISSING_PLUGIN{name, sourceVersion}` \| `OLDER_PLUGIN{name, sourceVersion, targetVersion}` \|
`MISSING_CREDENTIAL{id}` \| `CREDENTIAL_UNVERIFIABLE{id}` \| `EMPTY_LABEL{expression}` \| `OMITTED_SECRET{elementPath}`),
`path`.

## ApplyJournal (`$JENKINS_HOME/promotion/journal/<applyId>.xml`)

| Field | Notes |
|-------|-------|
| applyId, stagedImportId / requestId, actor, startedAt | |
| steps[] | `{targetFullName, rootDir, action: CREATE\|UPDATE, backupFile (UPDATE), writtenSha256, done}` |

Written and fsynced before the first change; updated after each step; deleted after success or completed rollback.
Presence at startup ⇒ `ApplyJournalRecovery` rolls back (R-11).

## PromotionFolderSettings (`<folder rootDir>/promotion.xml`; root: `$JENKINS_HOME/promotion/root.xml`)

| Field | Type | Rules |
|-------|------|-------|
| protectedFolder | boolean | set/unset with Item/Configure on the folder (root: Administer) |
| sources[] | `SourceLink` | names unique per folder |

**SourceLink**: `name` (valid Jenkins name, unique in folder), `rootUrl` (absolute `http(s)` URL, normalised with
trailing `/`), `identityFingerprint`, `publicKeyPem`, `addedBy`, `addedAt`, `lastTest{status, finalUrl, reason, at}`.
Changing `rootUrl` clears the fingerprint and requires re-confirming it. A key change detected on any call ⇒ calls fail
with `identity_changed` until the owner re-confirms (edge case "source identity key changes").

Effective sources for a destination = the destination folder's links plus those of its ancestors (closest wins on name
clash).

## TrustedController (source side, in `TrustedControllersConfiguration`, Overall/Administer)

| Field | Type | Rules |
|-------|------|-------|
| name | string | display name |
| fingerprint | string | unique |
| publicKeyPem | string | must hash to `fingerprint` |
| rootUrl | string | optional, used for "Promote to…" redirects |
| acceptedBy / acceptedAt | user id / instant | |
| revoked / revokedAt / revokedBy | | revoked ⇒ all calls refused immediately |
| scopes[] | `TrustScopeRule` | at least one |

**TrustScopeRule**: `sourceFolder` (full name on source, `""` = whole controller, requires explicit confirmation in UI),
`targetFolders[]` (full names on target, ≥ 1; prefix match on path segments).

## NonceStore (`$JENKINS_HOME/promotion/nonces.xml`)

`requestId → expiresAt` (timestamp + 10 min). Pruned by `PromotionMaintenance` and lazily on insert. Saved on every
insert (batched at most every 1 s).

## HandoffTicket (source side, in memory + `$JENKINS_HOME/promotion/handoff/<id>/`)

`id` (128-bit random), `targetFingerprint`, `itemFullName`, `exportingUser`, `bundleFile`, `expiresAt` (10 min),
`used` (single-use).

## PromotionRequest (`$JENKINS_HOME/promotion/requests/<id>/request.xml` + payload)

| Field | Type | Notes |
|-------|------|-------|
| id | string | `PR-<yyyyMMdd>-<6 random base32>` |
| protectedFolder | full name | highest protected ancestor (R-20) |
| destination | full name | import destination |
| origin | `Origin` | as StagedImport |
| items[] | paths | |
| requester | user id | |
| state | enum | see transitions |
| preview | `Preview` | |
| contentFingerprint | string | of the current payload |
| approval | `{approver, approvedAt, approvedFingerprint}` or null | |
| createdAt, expiresAt, updatedAt | instants | |
| failure | `{reason, at}` or null | |
| payload | staged bundle data (secrets `Secret`-encrypted) | |

**State transitions**

| From | Event | To | Guard |
|------|-------|----|-------|
| — | import/pull into protected area | `OPEN` | requester passes FR-009 checks at creation |
| `OPEN` | approve | `APPROVED` → immediately `APPLYING` | approver ≠ requester; approver has Item/Configure on protectedFolder now |
| `OPEN` | refresh preview (requester) | `OPEN` | re-pull (linked) ; preview and fingerprint replaced; approval cleared |
| `OPEN` | withdraw (requester) | `WITHDRAWN` | |
| `OPEN` | now > expiresAt | `EXPIRED` | `PromotionMaintenance` |
| `APPLYING` | re-pull fingerprint ≠ approvedFingerprint | `OPEN` | approval cleared, new preview, listeners notified |
| `APPLYING` | atomic apply succeeds | `APPLIED` | runs as approver with FR-009 checks |
| `APPLYING` | source unreachable / revoked / item gone / permission lost / apply error | `FAILED` | nothing changed (rollback) |
| `APPLYING` | restart | `FAILED` ("interrupted") | after journal rollback |

`FAILED`, `EXPIRED`, `WITHDRAWN`, `APPLIED` are terminal; payload deleted 24 h after reaching a terminal state; the
request record is kept for 90 days.

## PromotionHistoryEntry (`<item rootDir>/promotion-history/<epochMillis>-<id>.xml`)

| Field | Notes |
|-------|-------|
| id, timestamp | |
| action | `CREATED` \| `UPDATED` \| `ROLLED_BACK` |
| actor | user id who applied (API token owner / approver) |
| requester | for requests |
| origin | link name + fingerprint, or uploaded file name + SHA-256 |
| manifest | copy (no secrets) — needs ExtendedRead to view |
| diff | masked `ConfigDiff` — needs ExtendedRead to view |
| requestId | optional |

Kept up to `historyLimit` (oldest deleted). Not written for `UNCHANGED` rows.

## PromotionConfiguration (global)

`maxBundleSizeMb` (200, 1–4096), `stagingRetentionHours` (24, 1–720), `requestExpiryDays` (7, 1–90),
`allowedInternalAddresses` (list of host names or CIDRs; default empty), `historyLimit` (50, 1–1000).

## Relationships

```text
ItemGroup(folder) 1 ── 0..1 PromotionFolderSettings 1 ── * SourceLink
StagedImport * ── 1 destination ItemGroup ; StagedImport 1 ── 1 owner User
PromotionRequest * ── 1 protectedFolder ; 1 requester ; 0..1 approver
Item 1 ── * PromotionHistoryEntry
(source) TrustedControllersConfiguration 1 ── * TrustedController 1 ── * TrustScopeRule
Pairing: target's SourceLink.identityFingerprint == source's own fingerprint,
         and source's TrustedController.fingerprint == target's own fingerprint
```
