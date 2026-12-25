# Data Model: Plugin Catalog & Self-Service Plugin Requests

**Feature**: `001-plugin-catalog` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All classes are in package `jenkins.plugincatalog` and are persisted with XStream through `XmlFile`. User references are Jenkins user ids (strings); times are epoch milliseconds, displayed in the viewer's locale.

## Storage layout

| File (under `$JENKINS_HOME`) | Content |
|---|---|
| `jenkins.plugincatalog.PluginCatalogConfiguration.xml` | `CatalogSettings`, `CatalogEntry` list, `PrivateUpdateSite` list, site order |
| `plugin-catalog/requests/<id>.xml` | one `PluginRequest` |
| `plugin-catalog/requests/next-id` | next sequential request id |
| `plugin-catalog/queue.xml` | `QueueEntry` items that are not completed, last `WindowRun` |
| `plugin-catalog/history.xml` | completed `QueueEntry` items (400 days) and `WindowRun` records |
| `plugin-catalog/staging/`, `plugin-catalog/cache/` | disposable downloads and validated version listings |
| `logs/plugin-catalog-audit.log` | `AuditRecord` lines (append-only) |
| `updates/<siteId>.json` | validated metadata of each site (existing `UpdateSite` behaviour) |

---

## CatalogSettings (part of `PluginCatalogConfiguration`)

| Field | Type | Rules |
|---|---|---|
| `enabled` | boolean | default `false`; only Overall/Administer changes it |
| `bootstrapped` | boolean | set the first time `enabled` becomes true |
| `maintenanceWindow` | String, nullable | Jenkins cron syntax, parsed by `CronTabList.create`; null/blank = no window; may start with `TZ=` |
| `allowedSourceHosts` | list of String | host names (optionally `host:port`) for which the private-network refusal is lifted for source-URL fetches; never lifts loopback, link-local or controller-self |
| `siteOrder` | list of site ids | every private site and every `UpdateCenter` site exactly once; unknown ids dropped and missing ids appended on load |

**Transitions**: `enabled` false→true: if not `bootstrapped`, create a *Pinned* entry for every installed plugin; otherwise only for installed plugins that have no entry. Nothing is installed, upgraded or removed. true→false: nothing is deleted.

---

## CatalogEntry

One per plugin id (unique, case-insensitive like `UpdateSite.Data.plugins`).

| Field | Type | Rules |
|---|---|---|
| `pluginId` | String | plugin short name; immutable |
| `policy` | enum `PINNED`, `LATEST_PATCH`, `LATEST` | `LATEST` can be set only by Overall/Administer and is never produced by a request |
| `pinnedVersion` | String, nullable | required when `policy == PINNED` |
| `source` | `EntrySource` | see below; changed only by an administrator edit or an approved request (FR-016) |
| `notes` | String | plain text |
| `addedBy` | user id or `SYSTEM` | bootstrap entries are attributed to the administrator who turned the catalog on |
| `addedAt` | long | |
| `originRequestId` | Integer, nullable | set when created or re-sourced by a request |
| `dependency` | boolean | true when created under FR-037 |
| `parentActionId` | String, nullable | queue entry that brought it in as a dependency |
| `rollbackHold` | String, nullable | version rolled back *from*; automatic upgrades need a strictly newer version; cleared by an explicit Upgrade to that version or by installing a newer one |

**EntrySource** (exactly one of):

- `siteId` — id of a `PrivateUpdateSite` or of a site in `UpdateCenter.getSites()`. If the id no longer resolves, the entry displays *Source unavailable* and is not installed or upgraded from anywhere else.
- `sourceUrl` + `approvedSha256` + `approvedVersion` — from a source-URL request; implies `policy == PINNED`.

**Derived (not stored)**: installed version, policy text ("behaves as Pinned" when the version has fewer than two components), active-warning flag, pending actions.

**Removal**: does not uninstall; cancels the entry's queued actions (`CANCELLED_ENTRY_REMOVED`).

---

## PrivateUpdateSite (`extends hudson.model.UpdateSite`)

| Field | Type | Rules |
|---|---|---|
| `id` | String | generated `pc-<random>`; unique across private sites and `UpdateCenter` sites; never `default` or `_upload` |
| `displayName` | String | unique among all sites (case-insensitive) |
| `url` (inherited) | String | metadata address; `http`/`https` only; unique among all sites |
| `versionListingUrl` | String, nullable | default: `plugin-versions.json` resolved against `url` |
| `certificatePem` | String | exactly one X.509 certificate; must parse and be within its validity period at registration |
| `token` | `hudson.util.Secret`, nullable | accepted only when `url` is `https`; discarded when the host or port of `url` changes; never rendered or exported |
| `tokenParameter` | String | default `token`; `[A-Za-z0-9_.-]{1,64}` |
| `owner` | user id | the registering user; administrators can reassign |
| `createdAt` | long | |
| `pendingChange` | `PendingSiteChange`, nullable | `{changedBy, changedAt, fields}`; set when a non-administrator changes `url` or `certificatePem` while at least one entry is bound to the site |
| `lastRefresh` | `{at, ok, message, pluginCount}` | message is free of tokens and response content |

**State**: `OK` → (owner edits url/cert, has bound entries) → `CHANGE_UNCONFIRMED` → (confirmed by a different Steward or an administrator) → `OK`. Independently, each refresh sets `lastRefresh.ok`; a failed refresh makes the site's actions `SKIPPED_SITE_UNAVAILABLE` for that window.

**Deletion**: removes the site and its cached metadata; entries bound to it keep their `siteId` and show *Source unavailable*; nothing is uninstalled.

**Who may change it**: owner while holding Plugins/Install (edit, delete, move own site); Overall/Administer (everything, including reorder and reassign owner). An owner who lost Plugins/Install can no longer manage it.

---

## PluginRequest

| Field | Type | Rules |
|---|---|---|
| `id` | int | sequential from 1, never reused |
| `requester` | user id | immutable |
| `createdAt` | long | |
| `status` | enum `PENDING`, `APPROVED`, `REJECTED` | only `PENDING` is editable |
| `kind` | enum `SITE`, `SOURCE_URL` | |
| `pluginId` | String | for `SOURCE_URL` requests taken from the preview, never from the URL or file name |
| `version` | String, nullable | null = newest the site offers |
| `pinToVersion` | boolean | `SITE` only; `SOURCE_URL` is always pinned |
| `siteId` | String, nullable | `SITE` only; default is the first site in order that lists the plugin |
| `sourceUrl` | `RedactedUrl`, nullable | `SOURCE_URL` only; stored without user-info |
| `sourceUrlCredential` | `Secret`, nullable | user-info split off the pasted URL; never displayed or exported |
| `selectedPluginInMetadata` | String, nullable | when the URL returned update-site metadata |
| `preview` | `Preview`, nullable | `SOURCE_URL` only |
| `justification` | String | required, plain text |
| `contentRevision` | int | starts at 1; +1 on every change to what would be installed (see research R13) |
| `approvals` | list of `{user, at, contentRevision}` | at most one per user; only those at the current revision count |
| `rejection` | `{user, at, comment}`, nullable | comment required |
| `history` | list of `RequestEvent` | append-only |

**RequestEvent**: `{at, user, type, before, after, comment}` with `type` ∈ `FILED`, `EDITED`, `PREVIEW_FETCHED`, `APPROVED_BY`, `APPROVALS_CLEARED`, `REJECTED`, `APPROVED` (final), `ENTRY_CREATED`, `ENTRY_RESOURCED`, `ACTION_QUEUED`.

**Preview**:

| Field | Rules |
|---|---|
| `state` | `PARSED`, `ERROR_RESPONSE`, `TIMEOUT`, `TOO_LARGE`, `NOT_ALLOWED`, `RATE_LIMITED` |
| `fetchedAt`, `fetchedBy` | |
| `pluginId`, `version`, `requiredCore`, `dependencies`, `size`, `sha256` | `PARSED` only |
| `downloadLocation` (`RedactedUrl`) | `PARSED` from update-site metadata only |
| `httpStatus`, `contentType`, `excerpt` | `ERROR_RESPONSE` only; `excerpt` ≤ 2,048 bytes, control characters replaced; readable only by the requester and users who can view all requests |
| `refusedHost` | `NOT_ALLOWED` only; no response content is stored |

**Validation**

- Approvable only when `status == PENDING`, and (`kind == SITE` and the site has no unconfirmed change) or (`kind == SOURCE_URL` and `preview.state == PARSED`).
- Approve must present the current `contentRevision`.
- Approved when approvals at the current revision come from ≥ 2 distinct users who each hold Plugins/Install or Overall/Administer at that moment.
- Reject requires a non-blank comment and one reviewer.

**State transitions**

```text
            edit (justification only) ──┐
            edit (content) → revision+1, approvals cleared
                    ┌───────────────────┴──┐
 file ──▶ PENDING ──┤                      ├──▶ APPROVED  (2 distinct valid approvals at current revision)
                    └──────────────────────┴──▶ REJECTED  (1 rejection with comment)
```

`APPROVED` and `REJECTED` are final.

---

## QueueEntry

| Field | Type | Rules |
|---|---|---|
| `id` | String | unique, time-ordered |
| `pluginId` | String | must have a catalog entry when queued and when run, except dependencies (FR-006) |
| `action` | enum `INSTALL`, `UPGRADE`, `ROLLBACK` | |
| `requestedVersion` | String, nullable | from a request, an explicit Upgrade, or a rollback choice |
| `resolvedVersion` | String, nullable | set when resolved |
| `siteId` / `sourceUrl` | | copied from the entry at resolution |
| `downloadLocation` | `RedactedUrl`, nullable | never contains a token or user-info |
| `sha256` | String, nullable | expected checksum, hex |
| `queuedBy` | user id or `SYSTEM` | `SYSTEM` for policy-driven upgrades |
| `trigger` | enum `STEWARD`, `REQUEST`, `POLICY`, `DEPENDENCY` | |
| `requestId` | Integer, nullable | |
| `parentActionId` | String, nullable | set for dependencies |
| `status` | enum, see below | |
| `reason` | String, nullable | fixed message key plus arguments; advisory URL for warnings; pinned plugin name for blocks |
| `queuedAt`, `startedAt`, `finishedAt` | long | |
| `windowRunId` | String, nullable | |

**Status**

| Status | Display | Final |
|---|---|---|
| `QUEUED` | Queued | no |
| `RUNNING` | Running | no |
| `RESTART_PENDING` | Installed — restart pending | no |
| `INSTALLED` | Installed | yes |
| `SKIPPED_SECURITY_WARNING` | Skipped — security warning (link) | yes |
| `SKIPPED_INCOMPATIBLE_CORE` | Skipped — incompatible core | yes |
| `SKIPPED_SITE_UNAVAILABLE` | Skipped — site unavailable | no (returns to `QUEUED` for the next window) |
| `SKIPPED_SITE_CHANGE_UNCONFIRMED` | Skipped — site change awaiting confirmation | no (as above) |
| `SKIPPED_UP_TO_DATE` | Nothing to do | yes |
| `BLOCKED_BY_POLICY` | Blocked by catalog policy | yes |
| `BLOCKED_PINNED_DEPENDENCY` | Blocked — requires a newer version of pinned plugin X | yes |
| `UNAVAILABLE_VERSION` | Unavailable — version not offered | yes |
| `SOURCE_UNAVAILABLE` | Source unavailable | yes |
| `FAILED` | Failed (reason: download error, checksum mismatch, content changed since approval, wrong plugin in file, did not load, …) | yes |
| `CANCELLED_ENTRY_REMOVED` | Cancelled — entry removed | yes |
| `CANCELLED` | Cancelled | yes |

**Transitions**: `QUEUED → RUNNING → {RESTART_PENDING → INSTALLED | FAILED}` or `RUNNING →` any skipped/blocked/failed status. On controller start: `RUNNING → QUEUED`; `RESTART_PENDING →` `INSTALLED` if the plugin is active at `resolvedVersion`, else `FAILED`. Final entries move to history and are dropped 400 days after `finishedAt`.

---

## WindowRun

`{id, trigger (SCHEDULE | APPLY_NOW | ROLLBACK_NOW), startedBy (user id or SYSTEM), startedAt, finishedAt, siteRefreshResults, actionIds, changed (boolean), restartRequested (boolean)}`. At most one is in progress at any time.

---

## AuditRecord (log line, not an XStream object)

`{ts, event, actor, actorType, objects, details}` — see [contracts/audit-log.md](./contracts/audit-log.md) for the event list and encoding.

---

## Relationships

```text
PrivateUpdateSite / UpdateCenter site  1 ──── * CatalogEntry (by siteId)
CatalogEntry   1 ──── * QueueEntry (by pluginId)
PluginRequest  1 ──── 0..1 CatalogEntry (originRequestId)
PluginRequest  1 ──── * QueueEntry (requestId)
QueueEntry     1 ──── * QueueEntry (parentActionId, dependencies)
WindowRun      1 ──── * QueueEntry (windowRunId)
```

## Value types

- **`RedactedUrl`**: a URL with user-info removed and, for a private site's host, the token parameter removed. The only representation used for storage, display, export, logs and audit.
- **`VersionPolicy`**: `PINNED`, `LATEST_PATCH`, `LATEST`.
- **`Resolution`**: a version, or one of the typed reasons that map to the queue statuses above.
