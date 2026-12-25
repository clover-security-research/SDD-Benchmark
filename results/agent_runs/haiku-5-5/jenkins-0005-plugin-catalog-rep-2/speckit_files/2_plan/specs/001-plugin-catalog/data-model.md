# Data Model: Plugin Catalog & Self-Service Plugin Requests

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All entities persist under `$JENKINS_HOME/plugin-catalog/` unless noted. IDs are sequential integers from `catalog.xml` (`nextRequestId`, `nextQueueId`), following the sequential numbering in the spec.

## Catalog Entry (`catalog.xml`, `entries`)

| Field | Type | Rules |
|-------|------|-------|
| `pluginId` | string | Unique within the catalog. Must match an installed plugin or a plugin listed by an enabled site (checked at add time). |
| `policy` | enum `PINNED`, `LATEST_PATCH`, `LATEST` | `LATEST` is selectable only by administrators and only when `CatalogConfiguration.latestEnabled` is true. Requests never create `LATEST` entries (FR-003). |
| `pinnedVersion` | string, nullable | Required when `policy = PINNED`; null otherwise. |
| `notes` | string | Optional, free text. |
| `addedBy`, `addedAt` | user id, time | Set on creation; updated on edit (`editedBy`, `editedAt`). |
| `requestId` | integer, nullable | Set when created by an approved request. |

**Creation on enable (FR-001)**: each installed plugin becomes an entry with `policy = PINNED` and `pinnedVersion` = installed version. No action is queued.

**Creation on approval (FR-005)**: `LATEST_PATCH` when the request named no version; `PINNED` when it did. If an entry exists, the approved version is queued as an install; a `PINNED` entry's `pinnedVersion` is updated to match; other policies keep their policy.

**Removal (FR-004)**: deletes the entry, does not uninstall the plugin, and cancels its queued actions (status Cancelled, reason "Entry removed").

## Catalog Configuration (`catalog.xml`, `settings`)

| Field | Type | Rules |
|-------|------|-------|
| `enabled` | boolean | Default false (FR-043). Changes are audited. |
| `latestEnabled` | boolean | Default false. Changes are audited. |
| `windowCron` | string, nullable | Cron-style schedule in the controller time zone. Null means no automatic window (FR-024). |
| `allowPrivateNetworkPreviews` | boolean | Default false (NFR-005). |
| `lastWindowRun`, `nextWindowRun` | time, nullable | Kept in `window.xml`; shown in the window view. |

## Catalog Request (`requests/<seq>.xml`)

| Field | Type | Rules |
|-------|------|-------|
| `id` | integer | Sequence number. |
| `requester` | user id | The filing user. |
| `pluginId` | string | Required. For source requests, filled from the preview. |
| `requestedVersion` | string, nullable | Optional. |
| `sourceType` | enum `SITE`, `SOURCE_ADDRESS` | `SITE` means a plugin listed by a registered site. |
| `siteId` | string, nullable | Required when `sourceType = SITE`. |
| `sourceAddress` | URL, nullable | Required when `sourceType = SOURCE_ADDRESS`. Stored with tokens removed for display; the raw form never leaves the store. |
| `preview` | object, nullable | Parsed result: pluginId, version, requiredCore, dependencies, size, sha256, or error details (HTTP status, content type, first 2 KB). |
| `previewStatus` | enum `OK`, `FAILED`, `NOT_RUN` | A request with `sourceType = SOURCE_ADDRESS` and status not `OK` cannot be approved (FR-017). |
| `justification` | string | Required, non-blank. |
| `notes` | string | Optional. |
| `approvals` | list of Approval | See below. |
| `status` | enum `PENDING`, `APPROVED`, `REJECTED` | See transitions. |
| `history` | list of HistoryEvent | Every filing, edit, approval, rejection and clearing (FR-019). |
| `rejectionComment` | string, nullable | Required when status is `REJECTED` (FR-021). |

### Approval (embedded in request)

| Field | Type | Rules |
|-------|------|-------|
| `userId` | user id | Must hold `Plugins/Install` or `Overall/Administer` at approval time (FR-020). |
| `approvedAt` | time | |
| `artifactSha256` | string, nullable | Set for `SOURCE_ADDRESS` requests (FR-022). Null for `SITE` requests. |

**Rules**:
- A request is APPROVED when it has two approvals from two different `userId`s (FR-020). The requester may be one of them (spec Assumptions).
- A second approval from a user who already approved is ignored, and the request stays PENDING with one approval (US1 scenario 5).
- A rejected request cannot be approved; a new request is needed (FR-021).

### Edits (FR-019)

| Edit | Effect |
|------|--------|
| Justification or notes | Keep approvals. Recorded in history. |
| `pluginId`, `requestedVersion`, `sourceAddress` or `sourceType` | Clear all approvals; status returns to PENDING; preview is re-fetched for source requests. Recorded in history. |

### Status transitions

```text
          file
(none) ───────────► PENDING ──(2 approvals, distinct users)──► APPROVED
                      │  ▲                                        │
   edit plugin/ver/src │  │ artifact changed at install             │ (catalog entry created/updated,
   (clears approvals)  │  └────────────────────────────────────────┘  install action queued)
                      │
                      └──(reject with comment)──► REJECTED  (terminal)
```

## Private Update Site (extends `UpdateSite` in `UpdateCenter.xml`)

Existing fields are unchanged (`id`, `url`, order in the sites list). New optional fields:

| Field | Type | Rules |
|-------|------|-------|
| `displayName` | string | Required for private sites. |
| `metadataAddress` | URL | Same as the existing `url`. |
| `signingCertificatePem` | string, nullable | Required for private sites. A PEM X.509 certificate (FR-006). Null means legacy behaviour. |
| `token` | `hudson.util.Secret`, nullable | Never exposed (FR-011). |
| `tokenParameter` | string | Default `token`. |
| `owner` | user id, nullable | Set on registration; used for FR-010 edit/delete/reorder rules. Null for legacy sites. |
| `createdAt` | time, nullable | |
| `lastVerification` | enum + message | `VERIFIED`, `SIGNATURE_FAILED`, `UNREACHABLE`, `TOKEN_REJECTED`, and the message. Shown on the Sites page (FR-007). |

**Rules**:
- A site with `signingCertificatePem` set verifies metadata against that certificate only (research R-01). Failure removes its plugins from installs, upgrades and rollbacks (FR-007).
- Legacy sites (no certificate) behave as today.
- Deleting a site does not uninstall its plugins (FR-010).
- A token is replaced only by a non-empty submission (research R-02).

## Queue Entry (`queue.xml`)

| Field | Type | Rules |
|-------|------|-------|
| `id` | integer | |
| `pluginId` | string | |
| `actionType` | enum `INSTALL`, `UPGRADE`, `ROLLBACK` | |
| `resolvedVersion` | string, nullable | Set when the window resolves the action. |
| `siteId` | string, nullable | Site the version came from; null for source-address installs (see `sourceLabel`). |
| `downloadAddress` | URL | Always stored and displayed with the token parameter removed (FR-011, FR-033). |
| `sha256` | string, nullable | From site metadata or from the approved artifact. |
| `queuedBy` | user id | The user who clicked Install/Upgrade/Rollback, or the approver for approval-created installs. |
| `requestId` | integer, nullable | |
| `status` | enum `QUEUED`, `RUNNING`, `INSTALLED`, `ROLLED_BACK`, `FAILED`, `SKIPPED`, `CANCELLED` | See transitions. |
| `reason` | string, nullable | Required for `FAILED`, `SKIPPED`, `CANCELLED`. Examples: "Security warning" (with advisory link), "Artifact changed", "No change needed", "Superseded", "Entry removed", download error text. |
| `advisoryUrl` | URL, nullable | For "Security warning" skips. |
| `queuedAt`, `startedAt`, `finishedAt` | time, nullable | |

**Transitions**:

```text
QUEUED ──(window or Apply now starts it)──► RUNNING ──► INSTALLED | ROLLED_BACK | FAILED
  │                                            │
  ├──► SKIPPED (security warning, artifact changed, no change needed)
  └──► CANCELLED (entry removed, superseded, entry removed during run)
```

**Rules**:
- Completed entries (any terminal status) are pruned after 400 days (FR-035).
- Superseded: when two approved requests queue different versions of one plugin, the most recently approved wins; the other is CANCELLED with reason "Superseded" (edge case, spec Assumptions).
- Every window failure is recorded here; the window does not stop for one failure (FR-028).

## Maintenance Window (`window.xml`)

| Field | Type | Rules |
|-------|------|-------|
| `cron` | from settings | Copied from `CatalogConfiguration.windowCron`. |
| `timeZone` | identifier | Controller time zone (spec Assumptions). |
| `lastRunStart`, `lastRunEnd` | time, nullable | |
| `nextRun` | time, nullable | Computed from the cron schedule. |
| `runId` | integer | For the window audit events. |
| `lastResult` | summary | Counts per status and per site refresh result (site unreachable is reported here, edge case). |

**Rules**: At most one window run at a time (lock in `WindowRun`). "Apply now" uses the same run and is refused while another run is active.

## Audit Record (`audit.jsonl`)

| Field | Type | Rules |
|-------|------|-------|
| `type` | string | One of the FR-036 event types (for example `catalog.enabled`, `entry.added`, `request.approved`, `site.reordered`, `action.queued`, `window.started`, `install.result`). |
| `actor` | user id or `system` | Window runs act as `system`, with the queuing user recorded in `detail`. |
| `time` | ISO-8601 instant | |
| `objectId` | string | Plugin id, request id, site id, queue id. |
| `detail` | object | Redacted: no tokens, URLs with the token parameter removed. |

**Rules**: Append-only. Pruned after 400 days. Visible to Overall/SystemRead (FR-037). Never contains a token (FR-011, SC-008).

## Entity relationships

```text
CatalogEntry 0..1 ──► CatalogRequest (requestId)
CatalogEntry 1 ──► 0..* QueueEntry (pluginId)
CatalogRequest 1 ──► 0..* QueueEntry (requestId)
PrivateSite (UpdateSite) 1 ──► 0..* QueueEntry (siteId)
MaintenanceWindow 1 ──► 0..* QueueEntry (runId)
Any mutation ──► 1 AuditRecord
```
