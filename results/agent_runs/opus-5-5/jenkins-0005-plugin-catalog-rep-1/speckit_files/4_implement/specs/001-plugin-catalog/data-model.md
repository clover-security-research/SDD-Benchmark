# Data Model: Plugin Catalog & Self-Service Plugin Requests

**Feature**: `001-plugin-catalog` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All classes are in package `jenkins.plugins.catalog` (Jenkins core). Persistence is XStream XML under
`$JENKINS_HOME` (research R16). "User" fields store the Jenkins user id (`User#getId()`), resolved for display
with `User.getById(id, false)`; a missing user is shown as the raw id. All timestamps are `long` epoch millis,
rendered in the viewer's time zone. No entity stores a plaintext secret; the only secret is
`PrivateUpdateSite.token` (`hudson.util.Secret`).

---

## 1. PluginCatalogConfiguration (the "Catalog" settings)

`GlobalConfiguration`, category `Security`. File: `jenkins.plugins.catalog.PluginCatalogConfiguration.xml`.

| Field | Type | Rules |
|---|---|---|
| `enabled` | boolean | Default `false`. Admin only. First `false → true` transition triggers catalog seeding (FR-006). Each change audited (FR-001). |
| `seeded` | boolean | Internal. `true` once seeding ran; re-enabling does not re-seed. |
| `schedule` | String (cron, may be blank) | Blank = no schedule (default). Validated with `CronTabList.create(..).checkSanity()`; invalid → form error (US7-4). |
| `timeZone` | String (may be blank) | Blank = controller default. Must pass `CronTabList.getValidTimezone`. |
| `destinationAllowList` | List<String> | Hosts (`host.example.com`) or suffix patterns (`*.example.com`). Lowercased, no scheme/port/path, no bare `*`. |
| `allowHttpSites` | boolean | Default `false`. When `false`, private site metadata URLs must be `https` (FR-011). |

## 2. CatalogEntry

Stored in `plugin-catalog/entries.xml` (`CatalogEntryStore`), keyed by `pluginId` (unique).

| Field | Type | Rules |
|---|---|---|
| `pluginId` | String | Required; matches `[A-Za-z0-9_.-]+`; unique. |
| `policy` | `VersionPolicy` enum: `PINNED`, `LATEST_PATCH`, `LATEST` | `LATEST` settable only by admins (FR-010). `LATEST_PATCH` rejected when the baseline version has < 2 numeric components (spec edge case) and for source-URL bindings (R14). |
| `pinnedVersion` | String | Required iff `policy == PINNED`. |
| `source` | `BoundSource` (see 2a) | Required. Only changed by admin edit or approved request (US3-7). |
| `notes` | String | Optional, plain text, max 4000 chars. |
| `addedBy` / `addedAt` | String / long | Set on creation. |
| `originRequest` | Integer (nullable) | Request number that created the entry. |
| `hold` | `RollbackHold` (nullable) | See 2b. |
| `flags` | Set<`EntryFlag`> | Derived on load/refresh: `SOURCE_SITE_MISSING` (bound site deleted, FR-018), `CATALOG_DISABLED_SITE`. Entries with `SOURCE_SITE_MISSING` are skipped at windows. |

### 2a. BoundSource (value object, immutable)

| Variant | Fields | Meaning |
|---|---|---|
| `UpdateCenterSite` | `siteId` | A site in `UpdateCenter.getSites()` (e.g. `default`). Binding to a non-`default` UpdateCenter site is admin-only (spec edge case). |
| `PrivateSite` | `siteId` | A catalog `PrivateUpdateSite` (`catalog-…`). |
| `SourceUrl` | `url`, `artifactUrl`, `sha256`, `version` | Approved source-URL artifact. `url` = what the requester entered; `artifactUrl` = resolved download URL; `sha256` = approved hash (FR-029). |

### 2b. RollbackHold

| Field | Type | Rules |
|---|---|---|
| `version` | String | The rolled-back version. While set, windows do not auto-upgrade the entry (FR-039). |
| `setBy` / `setAt` | String / long | User who requested the rollback. |
| `queueActionId` | String | Rollback action that set the hold. |

Released only by an explicit Steward/admin `doReleaseHold` (audited).

## 3. PrivateUpdateSite (extends `hudson.model.UpdateSite`)

Stored in `plugin-catalog/sites.xml` (`PrivateSiteStore`), list order = Sites page order.

| Field | Type | Rules |
|---|---|---|
| `id` | String | `catalog-` + slug of display name; unique across `UpdateCenter` sites and catalog sites; immutable. |
| `displayName` | String | Required, ≤ 100 chars. |
| `url` (inherited) | String | Metadata URL. `https` required unless `allowHttpSites`. Change clears `token` (FR-016) and re-validates trust. |
| `certificatePem` | String | Required. Must parse as a single X.509 certificate; stored and shown (it is public). Shows subject, issuer, expiry. |
| `token` | `Secret` (nullable) | Never rendered (FR-015). Form leaves blank to keep; explicit "clear". |
| `tokenParameter` | String | Default `token`; `[A-Za-z0-9_.-]{1,64}`. |
| `owner` | String | Registering user. Only owner or admin may edit/delete/move (FR-003b). |
| `createdAt` | long | |
| `convertedFrom` | String (nullable) | Id of the UpdateCenter site converted via **Manage as private site** (FR-019). |

Derived/transient: last refresh time, last signature result, plugin count, version index (R6).

Ordering rules: `moveUp`/`moveDown` swap with the neighbour; an owner may move only their own site; admins any.
The order affects only which site a requester is offered first (FR-013), never `CatalogEntry.source`.

## 4. PluginRequest

One file per request: `plugin-catalog/requests/<number>.xml` (`PluginRequestStore`). Numbers are sequential from 1.

| Field | Type | Rules |
|---|---|---|
| `number` | int | Sequential, immutable. |
| `requester` | String | Filing user (must have Overall/Read). |
| `createdAt` | long | |
| `status` | `RequestStatus`: `PENDING`, `APPROVED`, `REJECTED` | See state machine. |
| `pluginId` | String | Required for site requests; taken from preview for source-URL requests. |
| `version` | String (nullable) | Optional for `LATEST_PATCH` site requests (resolved and shown at filing), required for `PINNED`. |
| `policy` | `VersionPolicy` | `LATEST_PATCH` or `PINNED` only (FR-010); `PINNED` forced for source URLs (R14). |
| `source` | `RequestSource`: `Site(siteId)` or `Url(url)` | Site chosen by requester; if none, first site in Sites order at filing time, stored explicitly. |
| `preview` | `SourcePreview` (nullable) | Required for `Url`; see 4a. |
| `justification` | String | Required, non-blank, ≤ 4000 chars. |
| `revision` | int | Starts at 1; `+1` on every substantive edit (plugin, version, source, policy). |
| `contentDigest` | String | SHA-256 hex of canonical substantive content + preview hash. |
| `approvals` | List<`Approval`> | `Approval{user, time, revision, contentDigest}`; at most one per user; never the requester. |
| `rejection` | `Rejection` (nullable) | `{user, time, comment}`; comment non-blank. |
| `catalogEntry` | String (nullable) | Plugin id of the entry created/used on approval. |
| `queueActionId` | String (nullable) | Install action created on approval (exactly once, FR-027). |
| `history` | List<`HistoryEvent`> | Append-only; see 4b. |

Derived for display (not stored): exact version that would be installed now, dependency plan, active warnings,
conflict warning when an existing `PINNED` entry differs (spec edge case).

### 4a. SourcePreview

| Field | Type | Notes |
|---|---|---|
| `fetchedAt`, `fetchedBy` | long, String | |
| `kind` | `PLUGIN_FILE`, `UPDATE_SITE_METADATA`, `UNRECOGNISED`, `BLOCKED`, `TIMEOUT`, `TOO_LARGE`, `ERROR` | |
| `pluginId`, `version`, `requiredCore`, `dependencies` (list of `{id, version, optional}`), `size`, `sha256`, `artifactUrl` | | For recognised kinds. `sha256` mandatory for approval. |
| `candidates` | List<String> | Plugin ids listed by metadata when the requester must pick one. |
| `httpStatus`, `contentType`, `bodyExcerpt` | int, String, String | `UNRECOGNISED` only; `bodyExcerpt` ≤ 2048 bytes decoded as UTF-8 with replacement, rendered escaped. |
| `message` | String | Human-readable reason for non-success kinds. |

URLs stored here are passed through `TokenRedactor` (requests never carry site tokens, but this is defensive).

### 4b. HistoryEvent

`{type, user, time, details}` where `type` ∈ `FILED`, `EDITED` (details: field → before/after), `APPROVED`,
`APPROVAL_REFUSED` (not stored — audit only), `REJECTED` (comment), `APPROVALS_RESET` (reason, cleared
approvers), `ADDED_TO_CATALOG`, `QUEUED` (action id), `INSTALLED`/`SKIPPED`/`FAILED` (from the queue action),
`PREVIEWED`. This list is the export content (FR-028).

### Request state machine

```text
            file (Overall/Read)
                  │
                  ▼
   ┌──────── PENDING ◄─────────────┐
   │   │  edit justification       │ edit substantive field
   │   │  (keeps approvals)        │ (revision++, approvals cleared,
   │   │                           │  APPROVALS_RESET logged)
   │   ├───────────────────────────┘
   │   │ approve (eligible, ≠ requester, revision matches, not already approved)
   │   │   └─ if distinct approvers ≥ 2 ──► APPROVED  (terminal; entry + queue action created once)
   │   │
   │   └ reject (eligible, comment required) ──► REJECTED (terminal)
   │
   └ edits/approvals on APPROVED or REJECTED are refused (US2-5)
```

## 5. QueueAction

Stored in `plugin-catalog/queue.xml` (`QueueStore`). Exported via `api/json` (see contracts).

| Field | Type | Rules |
|---|---|---|
| `id` | String | UUID. |
| `pluginId` | String | Must have a catalog entry at queue time and at run time (US6-5, FR-008). |
| `type` | `ActionType`: `INSTALL`, `UPGRADE`, `ROLLBACK`, `POLICY_UPDATE` | `POLICY_UPDATE` = automatic *Latest patch*/*Latest* update created by a window. |
| `requestedVersion` | String (nullable) | For rollbacks to a chosen version / pinned installs. |
| `resolvedVersion` | String (nullable) | Set when resolved. |
| `siteId` / `sourceUrl` | String | Site used (or redacted source URL). |
| `downloadLocation` | String | Redacted (FR-015, FR-035). |
| `sha256` | String | Of the committed artifact. |
| `dependencies` | List<`{pluginId, version, siteId}`> | Dependencies installed as part of the action. |
| `queuedBy` / `queuedAt` | String / long | `SYSTEM` for `POLICY_UPDATE`. |
| `originRequest` | Integer (nullable) | |
| `windowRunId` | String (nullable) | Run that processed it. |
| `status` | `ActionStatus` | See below. |
| `reason` | String (nullable) | Failure/skip detail, e.g. blocking dependency id, advisory URL. |
| `advisoryUrl` | String (nullable) | For `SKIPPED_SECURITY_WARNING`. |
| `startedAt` / `finishedAt` | long | |

`ActionStatus`: `QUEUED`, `RUNNING`, `AWAITING_RESTART`, `INSTALLED`, `SKIPPED_SECURITY_WARNING`,
`SKIPPED_INCOMPATIBLE_CORE`, `SKIPPED_SITE_UNAVAILABLE`, `SKIPPED_SOURCE_SITE_MISSING`, `SKIPPED_UP_TO_DATE`,
`FAILED` (with `reason`, e.g. "checksum mismatch", "artifact changed since approval", "dependency X unresolvable",
"security warnings unavailable", "not active after restart").

```text
QUEUED ─► RUNNING ─► AWAITING_RESTART ─► INSTALLED
                 │                   └─► FAILED (not active after restart)
                 ├─► SKIPPED_* (terminal)
                 └─► FAILED (terminal)
```

Retention: terminal actions with `finishedAt` older than 400 days are purged (FR-036). Duplicate guard: at most one
non-terminal action per `pluginId`; queuing another replaces nothing and is refused with a message.

## 6. WindowRun (Maintenance Window Run)

Stored in `plugin-catalog/windows.xml`.

| Field | Type | Notes |
|---|---|---|
| `id` | String | UUID. |
| `trigger` | `SCHEDULE`, `APPLY_NOW`, `ROLLBACK_NOW` | |
| `triggeredBy` | String (nullable) | User for manual triggers. |
| `startedAt` / `finishedAt` | long | |
| `actionIds` | List<String> | Actions processed. |
| `outcome` | `COMPLETED_NO_RESTART`, `RESTART_SCHEDULED`, `AWAITING_RESTART`, `SKIPPED_ALREADY_RUNNING`, `SKIPPED_PLUGIN_MANAGER_BUSY`, `CATALOG_DISABLED` | |
| `siteRefresh` | Map<siteId, result> | Per-site refresh/signature result (redacted). |

Invariant: at most one run with `finishedAt == 0` at any time (FR-034).

## 7. AuditEvent

Appended to `logs/plugin-catalog/audit.log` as JSON Lines and logged on `jenkins.plugins.catalog.audit`.

| Field | Type | Notes |
|---|---|---|
| `time` | ISO-8601 string | |
| `type` | `AuditEventType` | `CATALOG_ENABLED`, `CATALOG_DISABLED`, `CATALOG_SEEDED`, `ENTRY_ADDED`, `ENTRY_EDITED`, `ENTRY_REMOVED`, `REQUEST_FILED`, `REQUEST_EDITED`, `REQUEST_APPROVED`, `REQUEST_APPROVAL_REFUSED`, `REQUEST_REJECTED`, `REQUEST_APPROVALS_RESET`, `SITE_ADDED`, `SITE_EDITED`, `SITE_DELETED`, `SITE_REORDERED`, `SITE_TOKEN_CHANGED`, `SITE_TOKEN_CLEARED`, `ACTION_QUEUED`, `WINDOW_STARTED`, `WINDOW_FINISHED`, `ACTION_RESULT`, `HOLD_SET`, `HOLD_RELEASED`, `PREVIEW_BLOCKED`, `SETTINGS_CHANGED`. |
| `user` | String | Acting user (`SYSTEM` for scheduled windows). |
| `object` | String | e.g. `entry:git`, `request:42`, `site:catalog-northwind-plugins`, `action:<uuid>`. |
| `summary` | Map<String,String> | Before/after values; secrets never included; URLs redacted. |

## Relationships

```text
PluginCatalogConfiguration 1 ── * CatalogEntry ── 0..1 RollbackHold
CatalogEntry * ── 1 BoundSource ──(PrivateSite)──► PrivateUpdateSite
                                ──(UpdateCenterSite)──► hudson.model.UpdateSite
PluginRequest 1 ── 0..1 CatalogEntry (created or reused on approval)
PluginRequest 1 ── 0..1 QueueAction (install created on approval)
QueueAction * ── 0..1 WindowRun
QueueAction * ── 1 CatalogEntry (by pluginId)
AuditEvent → references any of the above by object key
```
