# Data Model: Job Bundles & Controller-to-Controller Promotion

**Feature**: `001-job-bundle-promotion` | **Date**: 2026-12-25

All persistent state is files under `$JENKINS_HOME`, written through `XmlFile`/`AtomicFileWriter` like the rest of core. Class names are in package `jenkins.promotion` unless qualified. Decisions referenced as R*n* are in [research.md](./research.md).

## Storage layout

```text
$JENKINS_HOME/
├── jenkins.promotion.PromotionConfiguration.xml     # global settings
├── promotion/
│   ├── root-settings.xml                            # FolderPromotionSettings for the top level
│   ├── trusted-controllers.xml                      # TrustedController list (source side)
│   ├── statistics.xml                               # PromotionStatistics
│   ├── pull-records/                                # PullRecord log, rolled by size
│   ├── staging/<stagedId>/                          # StagedImport
│   │   ├── staged.xml
│   │   ├── manifest.json
│   │   ├── items/…/config.xml                       # secrets in this controller's encrypted form
│   │   ├── preview.xml
│   │   └── journal/                                 # only while applying
│   └── requests/<requestId>/request.xml             # PromotionRequest (refers to a stagedId)
└── jobs/<folder>/
    ├── promotion.xml                                # FolderPromotionSettings
    └── jobs/<item>/promotions/<seq>/                # PromotionHistoryEntry
        ├── entry.xml
        ├── manifest.json
        ├── before.xml                               # absent for creations
        └── after.xml
```

## Entities

### Bundle (file, not stored as an object)

Defined in [contracts/bundle-format.md](./contracts/bundle-format.md). In memory: `bundle.BundleManifest` and a list of `bundle.BundleItem`.

### BundleManifest

| Field | Type | Rules |
|-------|------|-------|
| `formatVersion` | int | `1`; unknown versions are rejected |
| `source.url` | string | claim only unless the bundle was pulled over a link (FR-017) |
| `source.identityFingerprint` | string | SHA-256 fingerprint; claim only for uploads |
| `exportedBy` | string | user ID; claim only for uploads |
| `exportedAt` | instant | claim only for uploads |
| `items[]` | BundleItem | at least one; paths unique; each non-root item's parent is in the bundle |
| `plugins[]` | `{shortName, version}` | derived from `plugin="…"` attributes |
| `secrets` | SecretsProtection | `mode` = `none`, `passphrase` or `link` |

### BundleItem

| Field | Type | Rules |
|-------|------|-------|
| `path` | list of names | relative to the export root; each name passes `Jenkins.checkGoodName` |
| `kind` | string | XML root element name of the configuration |
| `type` | `JOB` \| `FOLDER` | folder when the source item is a `ModifiableTopLevelItemGroup` |
| `configSha256` | hex | must equal the digest of the entry's bytes |
| `secretStatus` | `NONE` \| `INCLUDED` \| `OMITTED` | `OMITTED` when the exporter lacked Item/Configure (FR-004) or chose not to include secrets |
| `secretCount` | int | number of secret positions |

### FolderPromotionSettings (`promotion.xml`)

| Field | Type | Rules |
|-------|------|-------|
| `protectedFolder` | boolean | changing it needs Item/Configure on the folder; each change adds a history entry |
| `sources[]` | SourceLink | names unique within the folder |

Never exported, never touched by import (FR-008, FR-021).

### SourceLink (target side)

| Field | Type | Rules |
|-------|------|-------|
| `name` | string | 1–64 chars, `[A-Za-z0-9._-]` |
| `url` | URI | `http`/`https`; must satisfy the permitted-address patterns when any are set |
| `publicKey` | bytes | recorded by the identity probe when the link was created |
| `fingerprint` | string | SHA-256 of `publicKey`; pulled bundles must verify against this key (FR-035) |
| `addedBy`, `addedAt` | string, instant | |
| `lastStatus`, `lastStatusAt` | enum, instant | `PENDING`, `ACTIVE`, `REFUSED`, `UNREACHABLE`; set by signed `status` calls |

Changing `url` re-runs the probe; a different key is treated as a new link and needs the fingerprint compared again.

### TrustedController (source side)

| Field | Type | Rules |
|-------|------|-------|
| `id` | string | random |
| `name` | string | display label, also shown under **Promote to…** |
| `url` | URI | `http`/`https`; used for the acceptance probe and for **Promote to…** links |
| `publicKey`, `fingerprint` | bytes, string | the fingerprint typed by the administrator must equal the probed key's |
| `scopes[]` | LinkScope | at least one |
| `acceptedBy`, `acceptedAt` | string, instant | Overall/Administer required |
| `revoked` | boolean | revoked entries are kept for audit and refuse everything |

### LinkScope

| Field | Type | Rules |
|-------|------|-------|
| `sourceFolder` | full name | an item is in scope when it is this folder or beneath it, compared by path segments |
| `destinationFolder` | full name on the target | a request must state exactly this destination |

### StagedImport (`staged.xml`)

| Field | Type | Rules |
|-------|------|-------|
| `id` | string | 128 random bits, URL-safe |
| `ownerId` | user ID | only this user may view, apply or discard (FR-018, FR-024) |
| `destination` | full name or empty for the top level | |
| `origin` | `UPLOAD` \| `LINK` | |
| `sourceLinkName`, `sourceFingerprint` | string | for `LINK` |
| `uploadFileName`, `bundleSha256` | string | for `UPLOAD`; identifies the file in history |
| `selectedItems[]` | paths | for `LINK`, what was asked of the source (used for refresh) |
| `createdAt`, `previewedAt` | instant | retention runs from `createdAt` |
| `previewDigest` | hex | see R9 |
| `requestId` | string or null | set when the staged import backs a request; such a staged import is exempt from retention |

No passphrase, session key, signature or nonce is stored.

### Preview (`preview.xml`) and PreviewRow

| Field | Type | Notes |
|-------|------|-------|
| `rows[]` | PreviewRow | one per bundle item |
| `warnings` | lists | missing plugins, older plugins, missing credential IDs, omitted secrets, labels matching no node |
| `blocked` | boolean | true if any row is `CONFLICT` or `NOT_PERMITTED`, or any blocking problem exists |
| `requiresRequest` | boolean | any `CREATE`/`UPDATE` row in or beneath a protected folder |
| `digest` | hex | |

PreviewRow: `path`, `kind`, `action` (`CREATE`, `UPDATE`, `UNCHANGED`, `CONFLICT`, `NOT_PERMITTED`), `reason`, `missingPermission`, `targetConfigSha256` (null for create), `newConfigSha256`, `secretMarkers[]` (`NEW`, `CHANGED`, `OMITTED`), `protectedBy` (full name of the protecting folder or null). Diffs are computed on demand from the staged and target files, not stored.

### PromotionRequest (`request.xml`)

| Field | Type | Rules |
|-------|------|-------|
| `id` | string | short sequential ID for people, plus the random staged ID internally |
| `destination` | full name | where the import was started |
| `protectedFolders[]` | full names | every protected folder affected; approver needs Item/Configure on all |
| `origin`, `sourceLinkName` or `uploadFileName`+`bundleSha256` | | |
| `items[]` | path + action | snapshot of the last preview |
| `requesterId` | user ID | |
| `approverId` | user ID or null | must differ from `requesterId` (FR-044) |
| `state` | enum | see below |
| `previewDigest` | hex | the content last previewed; approval must present the same value |
| `createdAt`, `expiresAt`, `approvedAt`, `closedAt` | instant | `expiresAt` = `createdAt` + expiry period at creation |
| `refreshes[]` | `{at, by, changed}` | on-demand and automatic refreshes (FR-047) |
| `failureReason` | string or null | for `FAILED` |

**State transitions**

```text
OPEN ──approve (digest matches, checks pass)──▶ APPROVED ──▶ APPLYING ──▶ APPLIED
  │                                                             └────────▶ FAILED
  ├──approve (content changed)──▶ OPEN (new preview, 409 to the approver)
  ├──refresh──▶ OPEN (new preview recorded)
  ├──link removed / source key changed──▶ FAILED
  └──expiresAt passed──▶ EXPIRED
```

`APPLIED`, `FAILED` and `EXPIRED` are terminal. `APPROVED` and `APPLYING` are passed through inside one approval call; a controller stop in `APPLYING` is resolved by the apply journal on restart to `FAILED` (rolled back).

### PromotionHistoryEntry (`entry.xml`)

| Field | Type | Visible with |
|-------|------|--------------|
| `sequence`, `at` | int, instant | Item/Read |
| `action` | `CREATED`, `UPDATED`, `PROTECTION_CHANGED` | Item/Read |
| `importerId` | user ID of the person whose action applied it | Item/Read |
| `origin`, `sourceLinkName`/`sourceFingerprint` or `uploadFileName`/`bundleSha256` | | Item/Read |
| `requestId`, `requesterId`, `approverId` | | Item/Read |
| manifest, before/after diff | files | Item/ExtendedRead, secrets masked |

### PullRecord (source side)

`at`, `controllerId` and fingerprint (or "unverified" with the remote address), `operation`, `actingUser` (as stated by the target), `destinationFolder`, `items[]`, `outcome` (`SERVED`, `REFUSED_SCOPE`, `REFUSED_REPLAY`, `REFUSED_EXPIRED`, `REFUSED_UNKNOWN`, `REFUSED_RATE`). Verified requests are always recorded individually; unverified refusals are recorded up to a per-address rate and then summarised, so the log cannot be used to fill the disk. Visible to Overall/Administer.

### PromotionConfiguration (global)

| Setting | Default |
|---------|---------|
| `maxBundleSizeMb` | 200 |
| `maxUnpackedSizeMb` | 1024 |
| `maxItems` | 5000 |
| `stagingRetentionHours` | 24 |
| `requestExpiryDays` | 7 |
| `permittedSourceAddresses[]` | empty (any `http`/`https` address) |

### PromotionStatistics

Counters: `bundlesExported`, `bundlesImported`, `itemsCreated`, `itemsUpdated`, `pulls`, `requestsOpened`, `requestsApproved`, `requestsExpired`; plus count/sum/max of preview-to-apply seconds.

## Permission matrix

| Action | Required |
|--------|----------|
| Export an item | Item/ExtendedRead on it; secrets only for items with Item/Configure |
| Import/pull: create an item | Item/Create on its immediate parent, plus the item type's create permission and applicability |
| Import/pull: update an item | Item/Configure on that item |
| Apply a staged import | be its owner, and the two rows above re-checked |
| Add/edit/test/remove a source; set protected | Item/Configure on the folder (Overall/Administer for the top level) |
| Pull from a source | the import permissions, and an active link on the destination folder |
| See a request | requester, or Item/ExtendedRead on an affected protected folder |
| Approve a request | Item/Configure on every affected protected folder, the import permissions for every item, and not the requester |
| Refresh a request | requester |
| History summary / detail | Item/Read / Item/ExtendedRead |
| Trusted controllers, pull records, settings | Overall/Administer |
