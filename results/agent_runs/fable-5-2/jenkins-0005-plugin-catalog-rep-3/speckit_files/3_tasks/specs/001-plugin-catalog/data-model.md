# Data Model: Plugin Catalog & Self-Service Plugin Requests

**Feature**: `001-plugin-catalog` | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All classes live in `jenkins.plugins.catalog`. Persistence is XStream through `hudson.XmlFile` under `$JENKINS_HOME/plugin-catalog/` unless stated. User references are Jenkins user ids. Times are epoch milliseconds.

**Rule for every entity**: no field ever holds an access token in clear text or an address with user-info or a query string, except `CatalogSite.token` (`Secret`) and the unredacted fields explicitly marked *internal* below, which are never exported or rendered.

## Settings: `PluginCatalogConfiguration`

`GlobalConfiguration`, category Security. File: `jenkins.plugins.catalog.PluginCatalogConfiguration.xml`.

| Field | Type | Notes |
|---|---|---|
| `enabled` | boolean | Default `false` (FR-001). |
| `maintenanceWindow` | String, nullable | Jenkins cron syntax, optional leading `TZ=`. Validated with `CronTabList.create`; invalid → save refused (FR-029). |
| `allowedInternalHosts` | List\<String\> | `host` or `host:port`, lower-cased. Lifts only the private-range rule for source links (FR-038). |
| `maxPluginSizeMb` | int | Default 100; range 1–1024. |

Only Overall/Administer may change any field. Each change writes an audit record.

## Catalog: `CatalogStore` (`catalog.xml`)

| Field | Type | Notes |
|---|---|---|
| `importedAt` / `importedBy` | long / String, nullable | Set once, at first enable; later enables do not import again (FR-002). |
| `entries` | Map\<String, CatalogEntry\> | Key = plugin id, case-insensitive; at most one entry per id (FR-003). |
| `provenance` | Map\<String, SourceRef\> | Plugin id → source of the copy last installed through the catalog (entries and automatic dependencies). Read by dependency resolution (FR-026). |
| `nextRequestNumber` | int | Sequential request numbers, starting at 1. |

### `CatalogEntry`

| Field | Type | Notes |
|---|---|---|
| `pluginId` | String | Plugin short name; `[A-Za-z0-9._-]+`. |
| `source` | SourceRef | See below. |
| `policy` | enum `PINNED`, `LATEST_PATCH`, `LATEST` | Changed only by administrators (FR-005). |
| `approvedVersion` | String | Pinned version for `PINNED`; baseline that defines the major.minor line for `LATEST_PATCH`; informational for `LATEST`. |
| `excludedVersion` | String, nullable | Version rolled back from; not installed automatically (FR-043). Cleared when a higher version is installed or a Steward explicitly queues an upgrade. |
| `notes` | String | Plain text. |
| `addedBy` / `addedAt` | String / long | |
| `requestNumber` | Integer, nullable | Originating request. |

Validation: `PINNED` needs `approvedVersion`; `source.kind == LINK` forces `PINNED` (FR-040); no policy ever selects a version lower than the installed one (FR-004).

Removing an entry: plugin stays installed; open queue entries for the id become `CANCELLED`; no further catalog actions for the id (FR-005).

### `SourceRef`

| Field | Type | Notes |
|---|---|---|
| `kind` | enum `UPDATE_CENTER`, `SITE`, `LINK`, `NONE` | `NONE` is displayed as *Source unavailable*. |
| `siteId` | String, nullable | For `SITE`. If the site no longer exists the entry is treated as `NONE` (FR-022). |
| `linkAddress` | String, nullable | For `LINK`: redacted address as entered. |
| `resolvedFileAddress` | String, nullable | For `LINK`, *internal*: the exact file address fetched at install time. |
| `sha256` | String, nullable | For `LINK`: approved fingerprint (FR-037). |

## Private update site: `CatalogSite` (`sites.xml`, ordered list)

| Field | Type | Notes |
|---|---|---|
| `id` | String | Generated, stable, never reused. |
| `displayName` | String | Unique, plain text. |
| `address` | String | Address of `update-center.json`. `http`/`https`; `https` required when a token is set (FR-025). No user-info. |
| `certificatePem` | String | X.509 signing certificate, trusted for this site only (FR-020). |
| `token` | `hudson.util.Secret`, nullable | Write-only in forms; never exported (FR-024). |
| `tokenParameterName` | String | Default `token`; `[A-Za-z0-9._-]+`. |
| `owner` | String | Registering user; administrators can reassign. |
| `createdAt` | long | |
| `pendingChange` | PendingSiteChange, nullable | See below. |
| list position | — | Order of the list is the site order (FR-027). |

Derived, not stored: `lastRefresh`, `lastResult` (plugin count, signature state, error category), certificate subject / thumbprint / validity.

### `PendingSiteChange`

`newAddress`, `newCertificatePem`, `proposedBy`, `proposedAt`.

State of a site:

```text
ACTIVE ──(non-admin changes address or certificate while ≥1 entry uses the site)──▶ CHANGE_PENDING
CHANGE_PENDING ──(different user with Plugins/Install or Administer confirms)──▶ ACTIVE (new values)
CHANGE_PENDING ──(proposer or administrator discards)──▶ ACTIVE (old values)
```

While `CHANGE_PENDING` the site supplies nothing (FR-023). Deleting a site removes it from the list and its cached listing; entries keep their `siteId` and read as `NONE`.

Edit, delete and move are allowed for the owner while they hold Plugins/Install, and for administrators (FR-022, FR-027).

## Request: `PluginRequest` (`requests/<number>.xml`)

| Field | Type | Notes |
|---|---|---|
| `number` | int | Sequential, immutable. |
| `requester` | String | Signed-in user; never anonymous. |
| `filedAt` | long | |
| `status` | enum `PENDING`, `APPROVED`, `REJECTED` | |
| `revision` | int | Incremented on every edit; approve/reject must name the revision seen. |
| `contentRevision` | int | Incremented when installable content changes (FR-012). |
| `kind` | enum `LISTED`, `LINK` | |
| `pluginId` | String | For `LINK`: taken from the preview (or chosen from a previewed listing). |
| `version` | String, nullable | Empty for `LISTED` means "newest listed when approved". |
| `pin` | boolean | "Pin to this version". Always true for `LINK`. |
| `source` | SourceRef | `UPDATE_CENTER` or `SITE` for `LISTED`; `LINK` otherwise. |
| `justification` | String | Mandatory, plain text, max 4 000 characters. |
| `preview` | LinkPreview, nullable | Only for `LINK`. |
| `approvals` | List\<Approval\> | Current approvals (for the current `contentRevision`). |
| `rejection` | Rejection, nullable | `user`, `time`, `comment` (mandatory). |
| `decidedAt` | long, nullable | Time of the transition out of `PENDING`. |
| `queueEntryId` | String, nullable | Install queued on approval (FR-017). |
| `history` | List\<RequestEvent\> | Append-only. |

Installable content (changes bump `contentRevision` and clear approvals): `pluginId`, `version`, `pin`, `source` (site or link address), and for links the previewed `pluginId` / `version` / `sha256`.

### `Approval`

`user`, `time`, `contentRevision`, `contentDigest` (SHA-256 over the installable content), `requesterIsApprover` (boolean, shown in history and export, US2-4).

### `LinkPreview`

| Field | Type | Notes |
|---|---|---|
| `outcome` | enum `PLUGIN`, `LISTING`, `DIAGNOSTIC`, `TIMEOUT`, `NOT_PERMITTED`, `RATE_LIMITED`, `TOO_LARGE` | |
| `fetchedAt` | long | |
| `pluginId`, `version`, `requiredCore`, `dependencies`, `size` | | For `PLUGIN` and for the chosen plugin of a `LISTING`. |
| `listedPluginIds` | List\<String\> | For `LISTING`, until one is chosen. |
| `sha256` | String, nullable | Fingerprint; null while pending. |
| `fingerprintState` | enum `NONE`, `PENDING`, `RECORDED`, `FAILED` | Approval needs `RECORDED` (FR-015). |
| `httpStatus`, `contentType`, `excerpt` | int, String, String | For `DIAGNOSTIC`; excerpt ≤ 2 048 bytes, control characters replaced. Visible only to requester, Plugins/Install, Administer, SystemRead (FR-036). |

### `RequestEvent`

`time`, `user`, `type` (`FILED`, `EDITED`, `PREVIEW_REFRESHED`, `APPROVED_BY`, `APPROVALS_CLEARED`, `REJECTED`, `BECAME_APPROVED`, `QUEUE_OUTCOME`), `changes` (list of field, old value, new value), `comment`.

### Request state machine

```text
            file
              │
              ▼
          PENDING ──edit (justification only)──▶ PENDING   (approvals kept)
              │  ──edit (installable content)──▶ PENDING   (approvals cleared, contentRevision+1)
              │  ──approve by user A───────────▶ PENDING   (1 approval; same user again: no change)
              │  ──approve by user B ≠ A───────▶ APPROVED  (entry created/updated, install queued)
              │  ──reject with comment─────────▶ REJECTED
              ▼
   APPROVED / REJECTED: immutable (FR-014)
```

Guards: approve/reject need Plugins/Install or Administer at that moment and the current `revision`; `LINK` requests need `fingerprintState == RECORDED`; whichever of two simultaneous decisions takes the lock first wins, the other is refused.

Effect of `APPROVED` (one atomic step):

- No entry for the id → create entry: policy `PINNED` if `pin` or `LINK`, else `LATEST_PATCH`; `approvedVersion` = requested (or newest listed) version; `source` = approved source.
- Entry exists → policy unchanged; `source` set to the approved source.
- Queue an `INSTALL` for the requested version with `requestNumber`. If the entry's policy does not allow that version, the queue entry is created as `BLOCKED` with reason "outside version policy" (FR-016).

## Queue: `QueueStore` (`queue.xml`)

### `QueueEntry`

| Field | Type | Notes |
|---|---|---|
| `id` | String | Generated. |
| `pluginId` | String | |
| `action` | enum `INSTALL`, `UPGRADE`, `ROLLBACK` | |
| `requestedVersion` | String, nullable | Explicit version (request, rollback choice); null = resolve by policy. |
| `resolvedVersion` | String, nullable | Set at resolution. |
| `sourceLabel` | String | Site display name, "Update center", or "Source link". |
| `downloadAddress` | String, nullable | Redacted (FR-045). |
| `sha256` | String, nullable | Hex. |
| `dependencies` | List\<ResolvedDependency\> | `pluginId`, `version`, `sourceLabel`, `downloadAddress` (redacted), `sha256`. |
| `queuedBy` | String | User id, or `window` for automatic upgrades. |
| `causedBy` | String, nullable | For automatic actions: user whose request, queued action or entry caused it (FR-049). |
| `requestNumber` | Integer, nullable | |
| `status` | enum, below | |
| `reason` | String, nullable | Plain text; for `FAILED`, `SKIPPED_SECURITY_WARNING`, `BLOCKED`, `AWAITING_RESTART` (restart unavailable). |
| `advisoryUrl` | String, nullable | For `SKIPPED_SECURITY_WARNING`. |
| `previousVersion` | String, nullable | Installed version before the action. |
| `queuedAt`, `startedAt`, `completedAt` | long | |

### Status transitions (FR-046)

```text
QUEUED ──cancel (Steward) / entry removed──▶ CANCELLED
QUEUED ──window, Apply now, Roll back now──▶ RUNNING
QUEUED ──resolution: policy or pin conflict──▶ BLOCKED ──admin changes policy──▶ QUEUED
                                               BLOCKED ──cancel──▶ CANCELLED
RUNNING ──file placed──▶ AWAITING_RESTART ──after restart, version active──▶ INSTALLED | ROLLED_BACK
                                           ──after restart, version not active──▶ FAILED
RUNNING ──download / checksum / manifest / fingerprint / site problem──▶ FAILED
RUNNING ──active security warning on plugin or dependency──▶ SKIPPED_SECURITY_WARNING
RUNNING ──controller stopped mid-run──▶ FAILED (interrupted)
```

Completed = `INSTALLED`, `ROLLED_BACK`, `FAILED`, `SKIPPED_SECURITY_WARNING`, `CANCELLED`. Completed entries are the history and are removed 400 days after `completedAt` (FR-048). `BLOCKED` entries stay open. When a request's queue entry completes, a `QUEUE_OUTCOME` event is added to the request.

Fixed reason texts used by acceptance scenarios: "outside version policy", "requires \<plugin\> \<version\>, pinned at \<version\>", "content changed since approval", "not available from \<site\>", "site signature not valid", "source unavailable", "site change awaiting confirmation".

## Audit record (`audit/audit-<yyyy-MM>.log`, one JSON object per line)

`time` (ISO-8601 UTC), `actor` (user id or `window`), `causedBy` (nullable), `action` (see [contracts/audit-log.md](./contracts/audit-log.md)), `target` (plugin id, site id, request number or queue entry id), `details` (map of plain strings; addresses redacted; never tokens). Append-only; files older than 14 months are deleted.

## Transient (not persisted)

- `SiteListing` / `ListedPlugin` / `ListedVersion`: verified listing content per source (research D4); cached per site in memory and in `plugin-catalog/cache/`.
- `InstallPlan`: resolved main plugin plus dependencies for one queue entry.
- `FetchLimiter`: per-user counters for previews and connection tests.

## Derived measures (FR-056)

| Measure | From |
|---|---|
| Request-to-installed time | `PluginRequest.filedAt` → `completedAt` of its queue entry with `INSTALLED` |
| Requests per month | `PluginRequest.filedAt` |
| Time to approval | `filedAt` → `decidedAt` where `APPROVED` |
| Rollback rate | `ROLLED_BACK` entries ÷ `INSTALLED` entries (queue history, or audit files beyond 400 days) |
