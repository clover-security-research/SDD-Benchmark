# Data Model: Plugin Catalog & Self-Service Plugin Requests

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Entities come from the spec's *Key Entities* section and from the functional requirements. Field names are the Java field names; persisted XML uses the same names. Storage files are described in plan.md.

## 1. CatalogSettings

Stored in `plugin-catalog.xml` (singleton).

| Field | Type | Default | Notes |
|---|---|---|---|
| `enabled` | boolean | `false` | FR-001, FR-044. Enabling writes an audit record and seeds the catalog (FR-002). |
| `latestPolicyEnabled` | boolean | `false` | Gates the *Latest* policy (spec Assumption, PRD Q1). |
| `maintenanceWindowCron` | String, nullable | `null` | Cron syntax in the controller time zone (FR-022). `null` means no schedule. Validated with `CronTabList`. |
| `seededAt` | timestamp, nullable | `null` | Set when FR-002 seeding has run, so re-enabling does not re-seed. |

## 2. CatalogEntry

Stored in `plugin-catalog.xml`. At most one per `pluginId` (spec Key Entities).

| Field | Type | Rules |
|---|---|---|
| `pluginId` | String | Required; unique. Matches the installed plugin short name. |
| `policy` | enum `PINNED`, `LATEST_PATCH`, `LATEST` | `LATEST` only when `latestPolicyEnabled`. `LATEST_PATCH` requires a derivable version line (research R9). |
| `pinnedVersion` | String, nullable | Required when `policy = PINNED`. Seeded from the installed version (FR-002). |
| `notes` | String | Optional, max length enforced at form level. |
| `addedBy` | String (user id) | Recorded on creation (FR-003). Seeded entries use `system`. |
| `addedAt` | timestamp | |
| `requestId` | Integer, nullable | Set when created by an approved request (FR-003, FR-020). |

**Validation rules**
- Adding or removing entries and changing `policy` require Overall/Administer (FR-035).
- Removing an entry does not uninstall the plugin. It stops further installs, upgrades, and rollbacks through the catalog (FR-004). Queued actions for it become `CANCELLED — removed from catalog` (spec edge case).
- A request approved for a plugin that already has an entry queues the requested version under the existing policy and does not create a second entry (FR-020).

## 3. CatalogRequest

Stored in `plugin-catalog-requests.xml`.

| Field | Type | Rules |
|---|---|---|
| `id` | int | Sequential, from `CatalogRequestStore` (spec Key Entities). |
| `requester` | String (user id) | Set on filing. |
| `pluginId` | String | Required. For a source-address request, taken from the preview. |
| `requestedVersion` | String, nullable | Optional. If set together with `pinRequested = true`, the approved entry is *Pinned* to it (FR-020). |
| `pinRequested` | boolean | Default `false`. |
| `source` | `SourceRef`, nullable | Set when the request uses a source address (see below). `null` for a plugin chosen from a registered site. |
| `siteId` | String, nullable | The registered site the plugin came from (FR-016). |
| `preview` | `SourcePreview`, nullable | The last successful preview. Required for source-address requests before submission (FR-015). |
| `justification` | String | Required. |
| `approvals` | list of `Approval` | Keyed by user id; a repeated approval by the same user is ignored (spec edge case). |
| `status` | enum `PENDING`, `APPROVED`, `REJECTED` | See state transitions. |
| `decision` | `Decision`, nullable | Final decision with user, time, and comment (FR-019). |
| `history` | list of `HistoryEvent` | Every edit and decision (FR-017, FR-040). |
| `createdAt` | timestamp | |

### SourceRef

| Field | Type | Rules |
|---|---|---|
| `address` | String | HTTP or HTTPS only. Redacted in UI and logs (research R7). |
| `kind` | enum `UPDATE_SITE_METADATA`, `PLUGIN_FILE` | Set by the preview. |

### SourcePreview

| Field | Type | Notes |
|---|---|---|
| `status` | enum `OK`, `HTTP_ERROR`, `TIMEOUT`, `TOO_LARGE`, `UNRECOGNISED`, `NETWORK_ERROR` | FR-014/015, US4. |
| `httpStatus` | int, nullable | Shown on failure. |
| `contentType` | String, nullable | Shown on failure. |
| `leadingBytes` | String, nullable | First 2 KB of the response, shown on failure (FR-015). |
| `pluginId`, `version`, `requiredJenkins`, `dependencies`, `sizeBytes` | nullable | Shown on success (FR-014). |
| `sha256` | String, nullable | Computed for direct plugin files, or from metadata. This is part of the approved artifact (research R7). |
| `candidates` | list of `{pluginId, version}`, nullable | Filled when the source is update-site metadata; the requester picks one (US4 scenario 2). |
| `fetchedAt` | timestamp | |

### Approval

| Field | Type |
|---|---|
| `userId` | String |
| `approvedAt` | timestamp |
| `artifact` | `{pluginId, version, sourceAddress, sha256}` snapshot |

**Validation rules**
- Two approvals from different users make the request `APPROVED` (FR-019).
- Approving is allowed only for users with Plugins/Install or Overall/Administer (FR-019, FR-035). A requester's own approval counts (research R13).
- Editing `pluginId`, `requestedVersion`, or `source.address` clears `approvals` (FR-018). Editing only `justification` keeps them. Each edit adds a `HistoryEvent` (FR-017).
- Source-address requests cannot be submitted until `preview.status = OK` (FR-015).

### HistoryEvent

| Field | Type |
|---|---|
| `type` | enum `FILED`, `EDITED`, `APPROVED`, `APPROVAL_CLEARED`, `REJECTED`, `APPLIED_TO_CATALOG` |
| `userId` | String |
| `at` | timestamp |
| `detail` | String (changed fields or comment) |

## 4. PrivateUpdateSite (extends existing `UpdateSite`)

Stored in `UpdateCenter.xml` as new optional fields on `hudson.model.UpdateSite`. Existing sites are unchanged.

| Field | Type | Rules |
|---|---|---|
| `id` | String | Existing `UpdateSite` id. |
| `name` | String | Display name (FR-006). |
| `url` | String | Metadata address (FR-006). HTTP or HTTPS. |
| `signingCertificate` | String, nullable | PEM (FR-006). When `null`, the site uses the Jenkins project certificate, as today (FR-008, FR-045). |
| `accessToken` | `hudson.util.Secret`, nullable | Never shown after save; used only for this site's reads and downloads (FR-007). |
| `tokenParameter` | String | Default `token` (FR-006). |
| `owner` | String (user id) | Set on registration. Only the owner and Overall/Administer may edit or delete (FR-011). |
| `createdAt` | timestamp | |
| position | int | Its place in `UpdateCenter.getSites()`. Private sites are ordered before the Jenkins project site (FR-009). |

**Validation rules**
- A site whose metadata is not signed by its registered certificate is not used. Its failure is shown on the Sites page and in the audit log (US3 scenario 3).
- Replacing a certificate rejects metadata until the new certificate is registered, and the change is audited (spec edge case).
- Deleting a site does not uninstall plugins installed from it (FR-011).

## 5. QueueAction

Stored in `plugin-catalog-queue.xml`.

| Field | Type | Rules |
|---|---|---|
| `id` | int | Sequential. |
| `pluginId` | String | Must be a catalog entry at queue time and at run time (FR-005, research R6). |
| `actionType` | enum `INSTALL`, `UPGRADE`, `ROLLBACK` | |
| `requestedVersion` | String, nullable | Set for a request-approved install, or a rollback target chosen by the Steward (FR-029). |
| `resolvedVersion` | String, nullable | Set at window time (FR-031). |
| `siteId` | String, nullable | The site the version came from (FR-031). |
| `downloadUrl` | String, nullable | Shown in the queue (FR-031). |
| `sha256` | String, nullable | Verified before install (spec Assumption: download integrity). |
| `queuedBy` | String (user id) | FR-031. |
| `queuedAt` | timestamp | |
| `requestId` | Integer, nullable | Source request (FR-031). |
| `status` | enum (see state transitions) | |
| `statusDetail` | String, nullable | Reason, advisory link, or checksum message. |
| `startedAt`, `finishedAt` | timestamp, nullable | |

## 6. MaintenanceWindow (value, held in CatalogSettings)

| Field | Type | Notes |
|---|---|---|
| `cron` | String, nullable | From `CatalogSettings.maintenanceWindowCron`. |
| `lastStartedAt`, `lastFinishedAt` | timestamp, nullable | Audited (FR-038). |
| `running` | boolean | Serialises windows (spec assumption, concurrent windows). |

## 7. AuditRecord (value; written to the audit log, not persisted in the XML stores)

| Field | Type | Notes |
|---|---|---|
| `at` | timestamp | |
| `actor` | String (user id, or `system` for windows) | |
| `event` | String | One of the FR-038 events, e.g. `catalog.enabled`, `request.approved`, `window.finished`. |
| `objectType`, `objectId` | String | e.g. `CatalogEntry`/`plugin-id`, `CatalogRequest`/`42`. |
| `detail` | String | Redacted; never contains a token. |

---

## State transitions

### CatalogRequest.status

```text
(filed) ──────────────────────────────► PENDING
PENDING ── second approval (distinct user) ──► APPROVED   (creates/updates entry; queues install)
PENDING ── reject with comment ──────────────► REJECTED   (no entry created)
PENDING ── edit plugin/version/address ─────► PENDING     (approvals cleared)
PENDING ── edit justification only ─────────► PENDING     (approvals kept)
APPROVED / REJECTED ──────────────────────────► terminal
```

### QueueAction.status

```text
QUEUED ──window or Apply now──► RUNNING ──► INSTALLED
QUEUED ──► SKIPPED   (security warning; detail links to advisory)
QUEUED ──► FAILED    (download/checksum/site unreachable/not listed on any site/unknown)
QUEUED ──► CANCELLED (entry removed from catalog; or permission withdrawn — see research R6)
RUNNING ──► FAILED   (install error; other queued actions still run)
RUNNING ──(controller restart before completion record)──► QUEUED   (re-run only if no completion record exists)
INSTALLED / SKIPPED / FAILED / CANCELLED ──► terminal, kept 400 days (FR-033)
```

`Failed` reasons used in the spec: `Failed — checksum mismatch`, `Failed — not listed on any site`, and the download or request failure reason. `Cancelled — removed from catalog` and `Cancelled — permission withdrawn` are the reasons for `CANCELLED`.

---

## Relationships

- `CatalogEntry` 0..1 ── 0..1 `CatalogRequest` (the request that created it; an entry can exist without a request, for example seeded or admin-added).
- `CatalogRequest` 1 ── 0..N `QueueAction` (approval queues an install; the Steward may later queue upgrades or rollbacks, linked only where they came from a request).
- `CatalogEntry` 1 ── 0..N `QueueAction` (by `pluginId`).
- `PrivateUpdateSite` 1 ── 0..N `CatalogRequest` (via `siteId`) and 0..N `QueueAction` (via `siteId`).
- `QueueAction` resolved dependencies are installed by the batch and are not separate queue rows (FR-024).
