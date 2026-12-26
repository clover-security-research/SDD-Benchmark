# Data Model: Job Bundles & Controller-to-Controller Promotion

Reasons for these choices are in [research.md](research.md). Persisted objects use `XmlFile` with XStream unless noted. Users are stored by ID and compared with `User.idStrategy()`.

## Where data is kept

```text
$JENKINS_HOME/
├── jenkins.promotion.PromotionConfiguration.xml
├── jenkins.promotion.TrustedControllers.xml
├── promotion/
│   ├── staging/<previewId>/          # preview.xml, items/<n>.xml
│   ├── requests/<requestId>/         # request.xml, items/<n>.xml
│   ├── transactions/<id>/            # journal.xml, backup/<n>.xml
│   ├── manifests/<journalId>.json.gz # bundle manifest of an import, stored once for all its history entries
│   ├── nonces/                       # accepted single-use values
│   ├── pulls/<yyyy-MM>.jsonl         # source-side audit
│   └── statistics.xml
└── jobs/<folder>/
    ├── promotion.xml                 # FolderPromotionSettings
    └── promotion-history/<entryId>/  # entry.xml, before.xml.gz, after.xml.gz
```

`<n>` is a row number. Names from a bundle are never used as file names. Staged items contain secrets only in this controller's own encrypted form.

## Bundle and manifest

Defined in [contracts/bundle-format.md](contracts/bundle-format.md).

## PromotionConfiguration (global)

| Field | Default | Rule |
|---|---|---|
| `maxBundleSizeMb` | 200 | ≥ 1 |
| `maxExpandedSizeMb` | 1024 | ≥ `maxBundleSizeMb` |
| `maxItems` | 5000 | ≥ 1 |
| `stagingRetentionHours` | 24 | ≥ 1 |
| `requestExpiryDays` | 7 | ≥ 1 |
| `allowedSourceHosts` | empty | Empty allows any host that is not forbidden |
| `permittedInternalHosts` | empty | Exact hosts exempt from the forbidden address list. This includes metadata addresses, but only if an administrator lists them |

## FolderPromotionSettings (per folder)

| Field | Notes |
|---|---|
| `protectedFolder` | Boolean. Changed only while holding the import lock |
| `protectionLog[]` | User, time, new value. Append-only |
| `sources[]` | `SourceLink` |

### SourceLink

| Field | Rule |
|---|---|
| `id` | UUID |
| `name` | Unique in the folder; passes `Jenkins.checkGoodName` |
| `url` | HTTP or HTTPS, no user information. A change clears the four fields below |
| `resolvedUrl` | Final base address, saved on confirmation |
| `publicKey`, `fingerprint` | SHA-256 fingerprint of the encoded key |
| `confirmedBy`, `confirmedAt` | Null until the owner confirms |

States: `UNCONFIRMED` → (owner confirms) → `WAITING_FOR_SOURCE` → (first successful list) → `ACTIVE`. A URL change, or a response signed by another key, returns it to `UNCONFIRMED`. A refusal from the source returns `ACTIVE` to `WAITING_FOR_SOURCE`.

## TrustedController (on the source)

| Field | Rule |
|---|---|
| `id`, `name` | Name is unique |
| `fingerprint` | Unique. Entered by the administrator |
| `publicKey` | Saved from the first valid request, or fetched from `address`. Must match `fingerprint` |
| `address` | Optional. Required for **Promote to…** |
| `exposures[]` | At least one `{sourcePath, destinationFolder}`, both full names |
| `acceptedBy`, `acceptedAt` | |

`sourcePath` follows renames and moves. Deleting the item removes the exposure. The source root cannot be exposed.

**Paths**: For an exposed folder, item paths are relative to it and only its contents can be pulled. For an exposed job, the path is the job's name.

## ImportPreview

| Field | Notes |
|---|---|
| `id` | Random UUID |
| `owner` | The only user who can see or apply it |
| `destination` | Item full name; empty for root |
| `origin` | `UPLOAD` (file name, SHA-256), `HANDOFF` (SHA-256) or `LINK` (source ID, fingerprint, selected paths) |
| `manifest` | A claim for `UPLOAD` and `HANDOFF`; verified for `LINK` |
| `rows[]` | `PreviewRow` |
| `digest` | See research R12 |
| `createdAt`, `expiresAt` | |

### PreviewRow

| Field | Notes |
|---|---|
| `index`, `path`, `type` | |
| `action` | `CREATE`, `UPDATE`, `UNCHANGED` or `BLOCKED` |
| `reason` | For blocked rows |
| `contentHash`, `targetHash` | Keyed hashes that include secret values |
| `secrets[]` | Locator and state: `NEW`, `CHANGED`, `UNCHANGED`, `KEPT_FROM_TARGET` or `BLANK` |
| `warnings[]` | Missing plugin, version difference, unknown credential ID, unmatched label |

Blocked reasons: not permitted, different item type, unknown item type, not allowed in this folder, invalid name, name differs only in case, containing folder missing.

The stored row is complete. What each viewer sees is reduced when rendered, following research R8.

A preview can be applied only if no row is blocked and at least one row would change something.

## PromotionRequest

| Field | Notes |
|---|---|
| `id` | Sequential number |
| `preview` | Current `ImportPreview` content, moved out of staging |
| `revision` | Increases whenever the preview changes |
| `requester`, `createdAt`, `expiresAt` | `expiresAt` never changes |
| `protectedFolders[]` | Every protected folder that contains, or is, a changed item |
| `approver`, `approvedAt`, `approvedDigest` | Cleared on return to open |
| `state`, `stateReason` | |

```text
            approve                 content matches              success
  OPEN ───────────────▶ APPROVED ───────────────────▶ APPLYING ─────────▶ APPLIED
   ▲ │                     │                             │ │
   │ │ expiry              │ differs / unreachable /     │ │ rolled back
   │ ▼                     │ controller restarted        │ ▼
   │ EXPIRED               │                             │ FAILED
   └───────────────────────┴─────────────────────────────┘
                             target changed
```

- `APPLIED`, `FAILED` and `EXPIRED` are final. Their staged content is deleted; the record stays for the audit trail.
- The expiry time is checked whenever a request is read or approved, not only by the cleanup task.
- After a restart, `APPROVED` returns to `OPEN`. `APPLYING` becomes `APPLIED` if its journal was committed, otherwise `FAILED`.
- Refresh is available only to the requester, in `OPEN`, for `LINK` origins.

## Transaction journal

| Field | Notes |
|---|---|
| `id`, `processId` | |
| `state` | `PREPARED` or `COMMITTED` |
| `steps[]` | Path, action, item directory relative to `$JENKINS_HOME`, backup number |
| `history` | Everything needed to write history after a crash |

Invariant: no item changes before the journal and all backups are on disk.

## PromotionHistoryEntry (per item)

| Field | Visible with |
|---|---|
| `time`, `action`, `importer`, `requester`, `approver`, origin | Item/Read |
| Manifest | Item/ExtendedRead, showing only entries for items the viewer can see |
| `before.xml.gz`, `after.xml.gz` | Item/ExtendedRead. Secrets are masked before saving, and `ExtendedReadRedaction` is applied for viewers without Item/Configure |

## Permissions

| Action | Requires |
|---|---|
| Export | Item/ExtendedRead on each item; Item/Configure for its secrets |
| Start an import or promotion, browse a source | Item/Create on the destination; Overall/Administer at the root |
| Create an item | Item/Create on the containing folder, plus item-type permission |
| Update an item | Item/Configure on it |
| Raise a request | Item/Create on the destination |
| Approve | Not the requester; Item/Configure on every folder in `protectedFolders`; everything above for the changes |
| Manage links, protection | Item/Configure on the folder |
| Manage trusted controllers, limits, statistics | Overall/Administer |

Every changing action also needs an authenticated user. All checks are repeated at the moment of apply.
