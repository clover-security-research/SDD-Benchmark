# Data Model: Job Bundles & Controller-to-Controller Promotion

All classes are in `jenkins.promotion` unless noted. Persistence uses `XmlFile` with `XStream2`, and atomic writes. Encryption, signing and matching rules are explained in [research.md](./research.md).

## Storage layout

| Path | Content | Lifetime |
|---|---|---|
| `<folder root dir>/promotion.xml` | `FolderPromotionSettings` | Until the folder is deleted |
| `<item root dir>/promotion-history/<timestamp>-<id>.xml` | `PromotionHistoryEntry` | Until the item is deleted |
| `$JENKINS_HOME/promotion/staging/<id>/` | `StagedImport` and its content | Until applied, moved to a request, or 24 h |
| `$JENKINS_HOME/promotion/requests/<id>/` | `PromotionRequest` and its content | Content deleted on closure; the record stays |
| `$JENKINS_HOME/promotion/journal/<id>/` | `ApplyJournal` | Until commit or rollback |
| `$JENKINS_HOME/promotion/handoff/<ticket hash>/` | `Handoff` | One use or 10 min |
| `$JENKINS_HOME/promotion/nonces` | Used nonces | 10 min each (covers ±5 min) |
| `$JENKINS_HOME/promotion/audit.log` | JSON Lines | Rotated |
| `$JENKINS_HOME/jenkins.promotion.*.xml` | `PromotionConfiguration`, `TrustedControllers`, `PromotionStatistics` | Permanent |

IDs in paths are random UUIDs and are parsed as such before any file access. Stored secrets are in `Secret` form under this controller's key. Passphrases are never stored.

## Bundle

Format: [bundle-format.md](./contracts/bundle-format.md).

| Field | Notes |
|---|---|
| `bundleId` | Random UUID |
| `manifest` | Items (path, type, SHA-256), source URL and fingerprint, exporter, time, plugins, omitted count |
| `configs` | One XML document per item, read one at a time |
| `secrets` | Item path, field path, index, ciphertext |
| `mode` | `none`, `passphrase` or `recipient` |

**Validation, before preview** (FR-018): size limit on compressed input and on expanded bytes counted while reading; at most 20,000 entries; only expected entry names; each path segment passes `Jenkins.checkGoodName`; no case-insensitive duplicates; manifest and entries match one to one; hashes match; no DOCTYPE or external entities; no raw Jenkins ciphertext; every placeholder has exactly one secret and the reverse; promotion settings and folder credential elements refused.

## FolderPromotionSettings

| Field | Notes |
|---|---|
| `protectedFolder` | boolean |
| `protectionChanges` | List of user, time, new value (FR-035) |
| `sources` | List of `SourceLink` |

Changing it needs Item/Configure on the folder. A protection change also takes the apply lock, so it cannot slip into a running apply.

### SourceLink

| Field | Rule |
|---|---|
| `linkId` | UUID created on save; a new one if the URL's identity is replaced by a different controller |
| `name` | Unique in the folder, `checkGoodName` |
| `rootUrl` | `http` or `https`, no user info, query or fragment |
| `publicKey` | Full pinned RSA key, at least 2048 bits |
| `confirmedBy`, `confirmedAt` | Who confirmed the fingerprint |
| `identityMismatch` | Set when another identity is seen; blocks use until confirmed again |

## TrustedController (on the source)

| Field | Rule |
|---|---|
| `linkId`, `targetFolder` | Must both match each signed request |
| `name`, `rootUrl`, `publicKey` | Target identity, fetched by the source and compared with the pasted fingerprint |
| `scope` | List of item full names; empty means nothing |
| `wholeController` | Explicit choice, default false |
| `acceptedBy`, `acceptedAt` | Requires Overall/Administer |

Revoking deletes the record. Scope is read on every request, so narrowing and revoking apply at once. An item is in scope if it equals a scope entry or lies beneath one, compared by path segment (`pay` does not cover `payments`).

## StagedImport

| Field | Notes |
|---|---|
| `id`, `owner`, `createdAt` | Accessible only to `owner`; five per user, oldest unused removed first |
| `destination` | Folder full name, or empty for root |
| `origin` | `UPLOAD` (unverified), `PULL` or `HANDOFF` (verified), with link and items |
| `content` | Validated bundle content with secrets under the local key |
| `contentDigest` | See research R14 |
| `preview` | Current `ImportPreview` |

## ImportPreview

| Field | Notes |
|---|---|
| `previewId` | New random ID for each computation; named by apply and approve |
| `contentDigest` | Content this preview describes |
| `rows` | `PreviewRow` per item |
| `warnings` | Missing or older plugins, credential IDs, labels, withheld secrets |
| `protectedFolders` | Protected folders affected; not empty means a request is needed |

`PreviewRow`: path, type, status (`CREATE`, `UPDATE`, `UNCHANGED`, `BLOCKED`), blocking reasons, baseline (SHA-256 of the target's `config.xml`, or absent), diff, access-control changes, secret changes.

Blocking reasons: `NOT_PERMITTED`, `NAME_NOT_AVAILABLE`, `TYPE_MISMATCH`, `TYPE_NOT_ALLOWED`, `NAME_REJECTED`, `PARENT_MISSING`, `UNSAFE_REFERENCE`. `NOT_PERMITTED` is evaluated for the acting user, so it does not prevent a requester from opening a request. All other reasons do.

The stored preview is complete. `PreviewView` filters it for each viewer (research R15). Only `PreviewView` may be passed to a page, API or CLI response.

## PromotionRequest

| Field | Notes |
|---|---|
| `id`, `requester`, `createdAt`, `expiresAt` | Expiry default 7 days |
| `destination`, `origin`, `items` | Item list never changes |
| `content`, `contentDigest`, `preview` | Content under review |
| `state`, `stateReason` | See below |
| `approver`, `approvedAt` | Cleared when content changes |

```text
             create
               │
               ▼     content or target changed, source unreachable,
        ┌──── OPEN ◄──── link revoked ─────────┐
        │      │                               │
 expiry │      │ approve(previewId)            │
        ▼      ▼                               │
    EXPIRED  APPROVED ── re-pull, re-check ────┘
                │ same content and baseline
                ▼
             APPLYING ──► APPLIED
                │
                └───────► FAILED  (rolled back; also after a restart)
```

- Only `OPEN` accepts approve or refresh. Transitions are made under a per-request lock and saved before acting.
- **Approve**: user is signed in and differs from the requester (compared with the security realm's ID strategy); `previewId` is current; not expired; Item/Configure on every protected folder affected; FR-011 for every item. All are checked again under the apply lock.
- **Refresh**: requester only. Linked sources are pulled again; uploads and handoffs recompute the comparison only.
- After a restart, `APPROVED` returns to `OPEN`. `APPLYING` becomes `APPLIED` if its journal committed, otherwise `FAILED`.
- Affected folders are tracked through renames. Deleting the destination fails the request.
- **Visible to**: requester and users with Item/Configure on an affected protected folder. Others get 404.

## ApplyJournal

| Field | Notes |
|---|---|
| `state` | `PREPARED`, `COMMITTED` |
| `actingUser`, `stagedId` or `requestId` | For attribution and request recovery |
| `updates` | Item directory relative to `$JENKINS_HOME`, before-image of `config.xml` |
| `creations` | Directories that did not exist before |
| `historyFiles` | History entries to remove on rollback |

Recovery refuses any path that resolves outside the Jenkins home's item directories.

## PromotionHistoryEntry

| Field | Item/Read | Item/ExtendedRead |
|---|---|---|
| Importer, time, approver | ✓ | ✓ |
| Source, with verified or unverified label | ✓ | ✓ |
| Masked diff | | ✓ |
| Manifest, without items the viewer cannot see | | ✓ |

Whether a secret changed is shown only with Item/Configure. Entries are written inside the transaction and have no edit or delete operation.

## PromotionConfiguration (global, Overall/Administer)

| Field | Default | Validation |
|---|---|---|
| `maxBundleSizeMb` | 200 | 1 to 2048 |
| `stagingRetentionHours` | 24 | at least 1 |
| `requestExpiryDays` | 7 | at least 1 |
| `allowedSourceHosts` | empty | Exact host or `*.example.com`; empty means no further restriction |
