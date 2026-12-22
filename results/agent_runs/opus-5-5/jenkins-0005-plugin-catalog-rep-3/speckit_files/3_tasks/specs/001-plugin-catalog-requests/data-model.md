# Data Model: Plugin Catalog & Self-Service Plugin Requests

**Feature**: `001-plugin-catalog-requests` | **Date**: 2026-12-13 | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

All types live in package `jenkins.plugins.catalog` (module `core`). Persistence is XStream via `hudson.XmlFile`
(layout in research R-12). "User id" means `hudson.model.User#getId()`; comparisons use the configured
`IdStrategy`. Timestamps are stored as epoch milliseconds and rendered/exported as ISO-8601 UTC.

---

## 1. PluginCatalogConfiguration (Catalog settings)

`GlobalConfiguration`, category *Security*; file `$JENKINS_HOME/jenkins.plugins.catalog.PluginCatalogConfiguration.xml`.

| Field | Type | Rules |
|---|---|---|
| `enabled` | boolean | Default `false` (FR-001). Change audited (`CATALOG_ENABLED` / `CATALOG_DISABLED`). |
| `initialImportDone` | boolean | Set after first enablement import (FR-002); re-enabling never re-imports. |
| `windowSchedule` | String (nullable) | Jenkins cron syntax, optional `TZ=` first line. Must parse with `CronTabList.create`; blank = no window (FR-029). |
| `allowedSourceHosts` | List&lt;String&gt; | Lower-cased host names or IP literals, exact match; validated as host syntax only. |

Only Overall/Administer may change any field (FR-007).

## 2. CatalogEntry

Stored in `plugin-catalog/entries.xml` as an ordered map keyed by `pluginId`.

| Field | Type | Rules |
|---|---|---|
| `pluginId` | String | Required, unique, matches `[A-Za-z0-9_.-]+`. |
| `policy` | `VersionPolicy` {`PINNED`, `LATEST_PATCH`, `LATEST`} | Required. `LATEST` settable only by administrators (spec Assumption). |
| `pinnedVersion` | String (nullable) | Required iff `policy == PINNED`. |
| `boundSiteId` | String (nullable) | Id of the site the plugin is resolved from: `default` (Jenkins project), another `UpdateCenter` site id, a private site id, `source-url:<requestId>`, or `null` (= *none*, not installable until rebound). |
| `notes` | String | Optional, admin-edited, plain text. |
| `addedBy` | String | User id or `SYSTEM` (initial import). |
| `addedAt` | long | |
| `originRequestId` | Integer (nullable) | Request that created the entry (FR-003, SC-005). |
| `rollbackHold` | `RollbackHold` (nullable) | See below. |

**Derived (not stored)**: `installedVersion` (from `PluginManager`), `sourceStatus` ∈ {`OK`, `SITE_REMOVED`, `SITE_PENDING`, `NO_SITE`, `CATALOG_DISABLED`}, `patchLine` (research R-06), `availableActions` (Install / Upgrade / Roll back, computed per viewer permission).

**RollbackHold**: `fromVersion` (String, the version rolled back from), `setBy`, `setAt`. Cleared when a Steward clicks **Clear hold** (audited) or when the index lists a version `> fromVersion` (FR-036).

**Rules**
- Created by: initial import (PINNED to installed version, `boundSiteId` = first `UpdateCenter` site listing the id, else `null`); administrator **Add**; request approval (FR-005).
- Edit/remove/rebind only by Overall/Administer (FR-004). Removal cancels its *Queued* actions (status `CANCELLED`, reason "Entry removed"), leaves the plugin installed, and is audited.
- An entry whose bound site is deleted gets `sourceStatus = SITE_REMOVED`; install/upgrade/rollback are refused (FR-017).

## 3. PrivateSiteRecord / PrivateUpdateSite

Records stored in `plugin-catalog/sites.xml` (ordered list = *Sites order*, FR-015). Each *Active* record
materialises a `PrivateUpdateSite extends UpdateSite` (id `catalog-<slug>`) held by `PrivateSiteRegistry`.

| Field | Type | Rules |
|---|---|---|
| `id` | String | `catalog-` + slug of display name, unique, immutable. |
| `kind` | {`REGISTERED`, `ADOPTED`} | `ADOPTED` = converted hand-configured `UpdateCenter` site (FR-018); keeps its place in `UpdateCenter.getSites()`. |
| `displayName` | String | Required, ≤ 100 chars. Immediate change, audited. |
| `owner` | String | User id of registrant (or converting admin). |
| `createdAt` | long | |
| `state` | {`PENDING_APPROVAL`, `ACTIVE`} | See transitions. |
| `approved` | `SiteConfig` (nullable) | Last approved `{url, certificatePem, certificateSha256, approvedBy, approvedAt}`; `null` until first approval. This is the configuration in use. |
| `pending` | `SiteConfig` (nullable) | Proposed URL/certificate awaiting approval (`proposedBy`, `proposedAt`). |
| `token` | `hudson.util.Secret` (nullable) | Encrypted; write-only; immediate change, audited without value (FR-016). |
| `tokenParam` | String | Default `token`; `[A-Za-z0-9_.-]{1,64}`. |
| `lastRefresh` | {`at`, `result` ∈ VALID/INVALID/CERT_MISMATCH/EXPIRED/UNREACHABLE, `pluginCount`, `message`} | Shown on Sites page. |

**Validation**: URL must be `https://`, absolute, no userinfo, no fragment; may not contain the `tokenParam` query
parameter. Certificate: single PEM X.509, parseable, currently valid; stored with its SHA-256 fingerprint.

**State transitions**

```text
(register by Steward) ──► PENDING_APPROVAL ──approve (other Steward | admin)──► ACTIVE
ACTIVE ──owner/admin edits URL or cert──► ACTIVE + pending≠null   (approved config stays in use)
ACTIVE + pending ──approve (not proposer; not owner unless admin)──► ACTIVE (approved := pending, pending := null)
ACTIVE + pending ──owner withdraws / admin rejects──► ACTIVE (pending := null)
any ──delete (owner | admin)──► (removed; bound entries → SITE_REMOVED)
UpdateCenter custom site ──"Manage as private site" (admin)──► ACTIVE, kind=ADOPTED, owner=admin
```

Approval eligibility: Plugins/Install or Overall/Administer, and user ≠ owner and ≠ proposer (FR-012). Edits,
delete and reorder: owner (with Plugins/Install) or Overall/Administer (FR-007).

## 4. PluginRequest

One file per request: `plugin-catalog/requests/<id>.xml`.

| Field | Type | Rules |
|---|---|---|
| `id` | int | Sequential from `requests/_next.txt`, starting at 1 (allocated under a lock). |
| `requester` | String | Authenticated, non-anonymous user with Overall/Read. |
| `createdAt` | long | |
| `kind` | {`SITE`, `SOURCE_URL`} | |
| `pluginId` | String | Required for `SITE`; for `SOURCE_URL` filled from preview. |
| `siteId` | String | For `SITE`: an *Active* private site id or an `UpdateCenter` site id; default suggestion = first site in Sites order listing the id, then `default`. |
| `sourceUrl` | String (nullable) | For `SOURCE_URL`; http(s) only; stored as entered (tokens are not expected here; the redactor is still applied on display). |
| `requestedVersion` | String (nullable) | Optional; `null` = newest eligible. |
| `pin` | boolean | Request to pin (only `PINNED` or `LATEST_PATCH` may result). |
| `justification` | String | Required, ≤ 4000 chars, plain text. |
| `preview` | `Preview` | Latest computed preview (below). |
| `contentRevision` | int | Incremented on every substantive change (research R-07). |
| `approvals` | List&lt;`Approval`&gt; | `{user, at, revision}`; valid = `revision == contentRevision`. |
| `status` | {`PENDING`, `APPROVED`, `REJECTED`} | |
| `rejection` | `{user, at, comment}` (nullable) | Comment required. |
| `resultEntryPluginId` / `resultQueueIds` | String / List&lt;Long&gt; | Set on approval (FR-027). |
| `history` | List&lt;`RequestEvent`&gt; | Append-only. |

**Preview**

| Field | Notes |
|---|---|
| `state` | `PENDING_FETCH`, `OK`, `NOT_A_PLUGIN`, `BLOCKED_ADDRESS`, `TIMEOUT`, `TOO_LARGE`, `UNSIGNED`, `ERROR` |
| `pluginId`, `name`, `version`, `requiredCore`, `sizeBytes`, `sha256` | From metadata or manifest. |
| `dependencies` | List of `{id, requiredVersion, resolvedVersion, siteId, change ∈ NEW/UPGRADE/SATISFIED, warnings[]}` from `CatalogResolver`. |
| `warnings` | List of `{pluginId, version, message, advisoryUrl}`. |
| `coreCompatible` | boolean |
| `httpStatus`, `contentType`, `excerpt` | Only for non-plugin responses; excerpt ≤ 2048 bytes, always rendered escaped. |
| `computedAt` | long |

**Approvability** (FR-024): `status == PENDING` ∧ `preview.state == OK` ∧ no warnings on target or dependencies ∧
`coreCompatible` ∧ resolution succeeded.

**RequestEvent** (`type`, `user`, `at`, `details` map): `FILED`, `EDITED` (with `field`, `before`, `after` per
changed field), `PREVIEW_UPDATED` (with old/new SHA-256), `APPROVED_BY`, `APPROVAL_REFUSED` (not persisted — only
audited), `APPROVALS_WITHDRAWN` (list of users, reason), `REJECTED`, `REQUEST_APPROVED`, `CATALOG_ENTRY_CREATED`,
`ACTION_QUEUED` (queue id).

**State transitions**

```text
PENDING ──edit justification only (requester)──► PENDING (approvals kept)
PENDING ──substantive edit | artifact SHA changes──► PENDING (revision++, approvals withdrawn)
PENDING ──valid approval #1──► PENDING
PENDING ──valid approval #2 (distinct, ≠ requester, eligible now, approvable)──► APPROVED
                                     └─► CatalogEntry create-or-reuse (FR-005) + QueueEntry INSTALL (FR-027)
PENDING ──reject with comment (eligible, ≠ requester)──► REJECTED
APPROVED | REJECTED ──any edit/approval/rejection──► refused (read-only, FR-026)
```

## 5. QueueEntry

One file per entry: `plugin-catalog/queue/<id>.xml`; `id` is a sequential long.

| Field | Type | Rules |
|---|---|---|
| `id` | long | |
| `pluginId` | String | |
| `action` | {`INSTALL`, `UPGRADE`, `POLICY_UPDATE`, `ROLLBACK`, `ROLLBACK_NOW`} | |
| `targetVersion` | String (nullable) | Requested target (rollback choice / requested version); `null` = resolve by policy. |
| `resolvedVersion` | String (nullable) | Set at resolution. |
| `siteId` | String | |
| `downloadUrl` | String | **Redacted** URL only (FR-037). |
| `expectedSha256` | String (nullable) | Approved SHA-256 for source-URL installs. |
| `installedSha256` | String (nullable) | Computed SHA-256 of installed artifact. |
| `dependencies` | List&lt;`{id, version, siteId, sha256, result}`&gt; | Artifacts installed with it. |
| `queuedBy` | String | User id, or `policy` for automatic updates. |
| `originRequestId` | Integer (nullable) | |
| `status` | {`QUEUED`, `RUNNING`, `INSTALLED`, `FAILED`, `SKIPPED_SECURITY_WARNING`, `CANCELLED`, `INTERRUPTED`} | |
| `reason` | String (nullable) | Redacted failure/skip reason; advisory URL for warnings. |
| `queuedAt`, `startedAt`, `finishedAt` | long | |
| `windowRunId` | String (nullable) | Correlates with window audit events. |

**Transitions**

```text
QUEUED ──window/Apply now picks it──► RUNNING ──► INSTALLED | FAILED | SKIPPED_SECURITY_WARNING
QUEUED ──entry removed──► CANCELLED
QUEUED ──catalog disabled──► QUEUED (kept, not run until re-enabled)
RUNNING ──controller restarts before finish──► INTERRUPTED (+ new QUEUED copy)
FAILED (reason "site unavailable") ──► new QUEUED copy for next window (edge case)
```

Only one non-terminal action per (`pluginId`) is allowed; queueing a second returns the existing one.
Terminal entries with `finishedAt` older than 400 days are deleted by `QueueHistoryCleanup` (FR-038).

## 6. WindowRun (transient + audit)

`{runId (UUID), trigger ∈ SCHEDULE/APPLY_NOW/ROLLBACK_NOW, startedBy, startedAt, finishedAt, actionIds[], restartScheduled}`.
Not persisted as its own file; represented by `WINDOW_STARTED`/`WINDOW_FINISHED`/`WINDOW_SKIPPED` audit records and
`windowRunId` on queue entries.

## 7. AuditRecord

Immutable JSON line (contract: [contracts/audit-log.md](contracts/audit-log.md)): `type`, `user` (`SYSTEM` for
scheduled runs), `timestamp`, `details` (redacted). Types enumerated by `AuditEventType` covering every event in
User Story 7 scenario 4.

## Relationships

```text
PluginCatalogConfiguration 1 ── * CatalogEntry ── 0..1 PluginRequest (originRequestId)
CatalogEntry * ── 0..1 PrivateSiteRecord | UpdateCenter site   (boundSiteId)
PluginRequest 1 ── * QueueEntry (originRequestId)
CatalogEntry 1 ── * QueueEntry (pluginId)
PrivateSiteRecord 1 ── 0..1 PrivateUpdateSite (runtime, when ACTIVE and catalog enabled)
every mutation ──► AuditRecord
```
