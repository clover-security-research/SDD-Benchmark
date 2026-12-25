# Data Model: Plugin Catalog & Self-Service Plugin Requests

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All entities are Java classes in `jenkins.plugincatalog`, persisted as XStream XML under `$JENKINS_HOME` (research R9). User references are user ids (`User.getId()`), never display names. Times are epoch milliseconds in storage and ISO-8601 in output.

## CatalogSettings (`PluginCatalogConfiguration`)

File: `jenkins.plugincatalog.PluginCatalogConfiguration.xml`

| Field | Type | Rules |
|---|---|---|
| `enabled` | boolean | Default `false` (FR-001). |
| `everEnabled` | boolean | Set on first enable; seeding (FR-002) happens only when it changes from `false` to `true`. |
| `maintenanceWindow` | String, nullable | Schedule in Jenkins cron syntax with optional first line `TZ=…`; must parse with `CronTabList.create`. Empty means no schedule (FR-034). |
| `allowedInternalHosts` | Set of String | Host names or `host:port`, lower-cased; allow internal-range targets for link fetching (FR-023). |

Changes require Overall/Administer and produce audit events `catalog.enabled`, `catalog.disabled`, `window.schedule.changed`, `link.allowlist.changed`.

## SourceRef (value object)

| Field | Type | Rules |
|---|---|---|
| `kind` | `SITE` \| `LINK` | |
| `siteId` | String | For `SITE`: id of a private site or of a site in the update center. |
| `requestNumber` | int | For `LINK`: the approved link request whose previewed file is the source (FR-014, FR-031). |

A `SourceRef` whose site no longer exists is *missing*: the entry is shown as having no usable source and cannot be installed or upgraded (FR-018).

## CatalogEntry

File: `plugin-catalog/entries.xml` (map keyed by plugin id, case-insensitive)

| Field | Type | Rules |
|---|---|---|
| `pluginId` | String | Unique. Plugin short name, `[A-Za-z0-9._-]+`. |
| `policy` | `PINNED` \| `LATEST_PATCH` \| `LATEST` | `LATEST` can be set only by an administrator. |
| `pinnedVersion` | String, nullable | Required when `policy = PINNED`. |
| `baselineVersion` | String, nullable | For `LATEST_PATCH`: version first approved or installed when the policy was set; fixes major.minor (FR-004). |
| `source` | SourceRef, nullable | Exactly one; `null` only for seeded plugins that no site offers (shown as missing source). |
| `sourceSwitchPending` | boolean | Set when the source changes; the next window installs the policy's version from the new source even if not newer, then clears it (FR-014). |
| `notes` | String | Free text, administrators only. |
| `addedBy`, `addedAt` | String, long | |
| `requestNumber` | Integer, nullable | Originating request. |
| `dependencyOf` | String, nullable | Plugin id that caused an automatically created entry (FR-036). |
| `heldBackVersion` | String, nullable | Version rolled back from; automatic upgrades skip it and anything older (FR-042). |

Rules:

- Created by: first enable (one per installed plugin, `PINNED` to the installed version), an administrator, an approved request, or dependency resolution.
- Edited and removed only by administrators. A request approval may change `source` (and nothing else) of an existing entry.
- Removing an entry cancels its queued actions (*Cancelled — entry removed*) and never uninstalls (FR-005).
- A link-sourced entry is always `PINNED` to the previewed version (FR-031).

## PrivateSite (`PrivateUpdateSite extends hudson.model.UpdateSite`)

File: `plugin-catalog/sites.xml` (ordered list; list order is the site order of FR-015)

| Field | Type | Rules |
|---|---|---|
| `id` | String | Generated, prefix `catalog-`; must not equal any update-center site id. Immutable. |
| `displayName` | String | Required, unique among private sites. |
| `url` | String | Metadata address, `http`/`https`, no user-info; `https` required when a token is set (FR-012). |
| `certificate` | String (PEM X.509) | Required, except for converted legacy sites (research R4). Must parse. |
| `token` | `hudson.util.Secret`, nullable | Write-only in every interface. |
| `tokenParameter` | String | Default `token`; `[A-Za-z0-9._-]+`. |
| `owner`, `createdAt` | String, long | Owner is the registering Steward (FR-010). |
| `convertedFrom` | String, nullable | Id of the legacy update-center site (FR-019). |
| `lastCheck` | transient/derived | Time, plugin count, signature result or failure message; shown on the Sites page (FR-011). |

Rules:

- Create: Plugins/Install. Edit, delete, move: owner or administrator (FR-018). Convert: administrator.
- Changing `url` or `certificate` invalidates cached metadata.
- Deleting a site never changes entries; entries pointing at it become *missing source*.
- No site operation changes any entry's `source` (FR-016).
- Effective source order = private sites in list order, then update-center sites in their existing order.

## PluginRequest

File: `plugin-catalog/requests/<number>.xml`

| Field | Type | Rules |
|---|---|---|
| `number` | int | Sequential from 1, never reused (FR-020). |
| `requester` | String | Signed-in, non-anonymous user (FR-009). |
| `createdAt` | long | |
| `pluginId` | String | For link requests, taken from the preview. |
| `version` | String, nullable | Requested version; `null` means "what the policy selects". |
| `pinRequested` | boolean | Approval creates a `PINNED` entry (FR-030). Always `true` for link requests. |
| `source` | SourceRef (kind `SITE`), nullable | For site requests; proposed by site order, changeable by the requester. |
| `link` | String, nullable | For link requests; `http`/`https`, no user-info. |
| `chosenPlugin` | String, nullable | Plugin picked from an update-site file link (FR-021). |
| `preview` | LinkPreview, nullable | Link requests only. |
| `justification` | String | Required, non-blank. |
| `approvals` | Map user id → time | A user counts once. |
| `status` | `PENDING` \| `APPROVED` \| `REJECTED` | |
| `decidedAt` | Long, nullable | |
| `history` | List of RequestEvent | Append-only. |

State transitions:

```text
PENDING --approve (2 distinct users holding review rights now)--> APPROVED   (final)
PENDING --reject (comment required)-----------------------------> REJECTED   (final)
PENDING --edit justification-----------------------------------> PENDING    (approvals kept)
PENDING --edit plugin | version | pin | source | link----------> PENDING    (approvals cleared, preview refetched)
```

Rules:

- Edit: requester only, only while `PENDING`, only while the requester's account exists (FR-026, edge case).
- Approve/reject: Plugins/Install or Overall/Administer. The requester may approve if they hold review rights.
- A link request cannot be approved unless `preview.state = OK` (FR-029).
- On approval (FR-030): create the entry (or change only `source` of an existing one and set `sourceSwitchPending`), and add a queue entry of action `INSTALL` linked to the request.

### RequestEvent

| Field | Type | Notes |
|---|---|---|
| `at`, `user` | long, String | |
| `type` | `FILED`, `EDITED`, `APPROVALS_CLEARED`, `APPROVED_BY`, `REJECTED_BY`, `PREVIEW_UPDATED`, `APPROVED`, `COMMENT` | |
| `field`, `oldValue`, `newValue` | String, nullable | For `EDITED` (FR-026). |
| `comment` | String, nullable | Required for `REJECTED_BY`. |

### LinkPreview

| Field | Type | Notes |
|---|---|---|
| `state` | `FETCHING`, `OK`, `FAILED` | |
| `fetchedAt` | long | |
| `pluginId`, `version`, `requiredCore` | String | When `OK`. |
| `dependencies` | List of (id, version, optional) | When `OK`. |
| `size` | long | Bytes of the plugin file. |
| `sha256` | String | Fingerprint used at install time (FR-031). |
| `fileUrl` | String | Address of the plugin file (the link itself, or the address listed in the update-site file). |
| `failureKind` | `NOT_RECOGNISED`, `TIMEOUT`, `TOO_LARGE`, `ADDRESS_NOT_ALLOWED`, `ERROR` | When `FAILED`. |
| `httpStatus`, `contentType` | Integer, String | When `NOT_RECOGNISED`. |
| `excerpt` | String, ≤ 2 KB | Plain text; never present for `ADDRESS_NOT_ALLOWED`; visible only per FR-007/FR-024. |

## QueueEntry

File: `plugin-catalog/queue.xml`

| Field | Type | Rules |
|---|---|---|
| `id` | long | Sequential. |
| `pluginId` | String | |
| `action` | `INSTALL`, `UPGRADE`, `ROLLBACK` | |
| `requestedVersion` | String, nullable | From a request or a chosen rollback target. |
| `resolvedVersion` | String, nullable | Set when the window resolves the action. |
| `source` | SourceRef | Source at resolution time. |
| `downloadUrl` | String, nullable | Always redacted (FR-012). |
| `sha256` | String, nullable | Hex. |
| `queuedBy` | String | User id, or `maintenance-window` for automatic upgrades. |
| `causeEntry` | String, nullable | Entry (or dependent plugin) that caused an automatic action. |
| `requestNumber` | Integer, nullable | |
| `windowRunId` | Long, nullable | |
| `status` | see below | |
| `reason` | String, nullable | Redacted, localisable code plus arguments. |
| `advisoryUrl` | String, nullable | For `SKIPPED_SECURITY_WARNING`. |
| `queuedAt`, `startedAt`, `finishedAt` | long | |

Status transitions:

```text
QUEUED ──window──> RUNNING ──> INSTALLED
                           ├─> ALREADY_INSTALLED
                           ├─> FAILED                    (reason: download, checksum, fingerprint mismatch,
                           │                              outside policy, dependency pinned, no source,
                           │                              version not offered, requires newer Jenkins, …)
                           └─> SKIPPED_SECURITY_WARNING  (advisoryUrl)
QUEUED ──entry removed / cancelled──> CANCELLED
```

Rules:

- Queue: Plugins/Install, catalog on, entry exists and has a usable source.
- At most one `QUEUED` entry per plugin and action; a repeated click returns the existing one.
- Entries with a final status are history; removed after 400 days (FR-045).
- Exported fields (page and API) are exactly the columns of FR-043; no other field of a site is reachable from a queue entry.

## WindowRun

Stored with the queue.

| Field | Type | Notes |
|---|---|---|
| `id` | long | |
| `trigger` | `SCHEDULE`, `APPLY_NOW`, `ROLLBACK_NOW` | |
| `startedBy` | String, nullable | User for `APPLY_NOW`/`ROLLBACK_NOW`. |
| `startedAt`, `finishedAt` | long | |
| `installedCount`, `failedCount`, `skippedCount` | int | |
| `restart` | `NOT_NEEDED`, `REQUESTED`, `NOT_SUPPORTED` | FR-039. |

Only one run exists without `finishedAt`.

## AuditRecord

Not stored as an object; one line per event in the audit log. Format and event names: [contracts/audit-log.md](./contracts/audit-log.md).

## Relationships

```text
CatalogSettings 1 ── * CatalogEntry * ── 0..1 SourceRef ──> PrivateSite | update-center site | PluginRequest (link)
PluginRequest 1 ── 0..1 CatalogEntry (created by)      PluginRequest 1 ── * QueueEntry
CatalogEntry 1 ── * QueueEntry                          WindowRun 1 ── * QueueEntry
```
