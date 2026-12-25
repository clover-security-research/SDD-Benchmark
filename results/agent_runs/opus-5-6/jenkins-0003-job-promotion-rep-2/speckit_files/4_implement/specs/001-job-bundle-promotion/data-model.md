# Data Model: Job Bundles & Controller-to-Controller Promotion

Stored data uses `XmlFile`/XStream and atomic writes. Types are in `jenkins.promotion` and `@Restricted(NoExternalUse.class)` unless listed in [extension-points.md](contracts/extension-points.md).

## Storage layout

```text
$JENKINS_HOME/
├── jenkins.promotion.PromotionConfiguration.xml   # limits and allowed addresses
├── promotion/
│   ├── trusted-controllers.xml    # source side
│   ├── nonces.log                 # source side, replay protection
│   ├── statistics.xml
│   ├── pending/<id>/              # import.xml, <n>.xml configs, secrets.sealed
│   ├── requests/<id>/             # requests for top-level imports
│   └── journal/<id>/              # journal.xml, original configs
└── jobs/<folder>/
    ├── promotion.xml              # FolderPromotionSettings
    ├── promotion-requests/<id>/   # request.xml plus the staged payload
    └── promotion-history/<time>-<id>.xml   # in every promoted item, job or folder
```

## FolderPromotionSettings

| Field | Notes |
|---|---|
| `protected` | Covers the folder itself and everything inside it |
| `protectionChangedBy`, `protectionChangedAt` | Last change; every change is also logged |
| `sources` | List of SourceLink |
| `shares` | List of Share |

- Effective sources are the folder's own plus its ancestors'.
- An item is protected if it, or any ancestor, is a protected folder.
- An unreadable file means protected, with no sources or shares.

## SourceLink (target side)

| Field | Validation |
|---|---|
| `id` | Random, unique |
| `name` | Required; unique among the folder's effective sources |
| `url` | `http` or `https`; no user info, query or fragment; ends with `/` |
| `publicKey`, `fingerprint` | RSA key confirmed by the owner; SHA-256 |
| `confirmedBy`, `confirmedAt` | |

Changing `url`, or observing another identity, makes the link unusable until the fingerprint is confirmed again.

## TrustedController (source side)

`fingerprint` (unique SHA-256), `name`, `url` (used by **Promote to…**), `acceptedBy`, `acceptedAt`. Removing it makes its shares unusable immediately. Accepting the same fingerprint again does not revive them: a share is valid only if created after `acceptedAt`.

## Share (source side)

| Field | Notes |
|---|---|
| `id` | Random |
| `controllerFingerprint` | Must refer to a TrustedController |
| `destination` | Full name of one target folder; exact match, subfolders not included |
| `includeFolderCredentials` | True only if the sharer could manage credentials in every contained folder |
| `createdBy`, `createdAt` | |

The shared folder is the one whose `promotion.xml` holds the share, so it follows a source rename. An in-memory index by (`controllerFingerprint`, `destination`) is built after items load and maintained by an `ItemListener`; the stored share is checked again on use.

## StagedImport

| Field | Notes |
|---|---|
| `id` | 128-bit random |
| `submittedBy`, `createdAt` | Only the submitter may see it; expires after the retention period |
| `origin` | `UPLOAD` (file name, claimed manifest data) or `LINK` (source link, verified identity, selection) |
| `destination` | Folder, or empty for top level |
| `integrityProtected` | False for bundles without a passphrase |
| `entries` | List of StagedEntry |

**StagedEntry**: `path`, `typeName`, `configFile` (numeric name; encrypted like the secrets, since a file made by hand may contain passwords as plain text), `sha256`, `secrets` (list of `id`, `elementPath`, `codec`, `state` = included, omitted or unsupported), `plugins`.

Validation: every path segment passes `Jenkins.checkGoodName` and contains no separator; no duplicate paths, including names differing only by case; a parent inside the bundle must be a folder; a root element that resolves to something other than a `TopLevelItem` is rejected; size and count limits apply.

## Preview (calculated, not stored)

- `version`: opaque HMAC, see [research R6](research.md#r6-staging-preview-and-what-you-reviewed-is-what-lands).
- `requiresApproval`, `protectedFolders`, `applicable`.
- `rows`: `path`, `action` (`CREATE`, `UPDATE`, `UNCHANGED`, `CONFLICT`, `NOT_PERMITTED`), reason, `secretsChanged`, `secretsOmitted`, `fieldsLeftEmpty`, `accessChanged`, `credentialsChanged`, `warnings`, `diffVisible`.

A root type that cannot be resolved, usually because of a missing plugin, is a prominent warning rather than a rejection: apply is allowed, then fails and rolls back everything.

`CONFLICT` always blocks. `NOT_PERMITTED` blocks a direct apply. For a request it is evaluated for the approver; the requester needs only the FR-041 permissions. A name taken by a hidden item is refused for the whole import and never appears as a row.

## PromotionRequest

Fields: `id`, `requester`, `createdAt`, `expiresAt` (fixed at creation), `payload` (StagedImport data), `previewVersion`, `state`, `approver`, `approvedAt`, `approvedVersion`, `notice`, `finishedAt`, `journalId`.

```text
             approve            content matches         success
  ┌──► OPEN ─────────► APPROVED ───────────────► APPLYING ─────► APPLIED
  │     │ │               │                         │
  │     │ └─ cancel ─► CANCELLED                    └─ failure or restart ─► FAILED
  │     └─ time limit ─► EXPIRED
  └──────────── content changed, or source/share unavailable
```

- APPROVED → OPEN clears `approver` and `approvedVersion`, stores the new preview if there is one, and sets `notice`.
- Only the requester can refresh or cancel, and only while OPEN. Refresh applies only to `LINK` origin.
- Expiry is checked on every access; the periodic task only tidies up. It applies to OPEN requests.
- On restart, APPROVED returns to OPEN. APPLYING becomes APPLIED if its journal was committed, otherwise FAILED.
- Every transition compares the current state under a per-request lock.
- The secret payload is deleted in every final state.

## Journal

`id`, `state` (`PREPARED`, `COMMITTED`, `ROLLED_BACK`), `appliedBy`, `updated` (item, config path relative to `$JENKINS_HOME`, backup file, SHA-256), `created` (relative directories), `historyFiles`. Recovery refuses any path that resolves outside `$JENKINS_HOME`'s item directories.

## PromotionHistoryEntry

- Visible with Item/Read: `importer`, `time`, `sourceName` or `fileName`, `requester`, `approver`, `action`, whether the source was verified.
- Visible with Item/ExtendedRead: masked diff and this item's manifest details.
- Never stores names of, or counts for, other items in the bundle.

## PromotionConfiguration

`maxBundleSizeMb` 200, `retentionHours` 24, `requestExpiryDays` 7, `allowedAddresses` empty (host names, IPs or CIDR). System properties: maximum items 5,000; expanded size ten times the bundle size. All numbers must be positive.

## PromotionStatistics

Counters: exports, itemsCreated, itemsUpdated, imports, pulls, requestsOpened, requestsApproved, requestsExpired. Also the last 1,000 preview-to-apply durations, from which the median is calculated.
