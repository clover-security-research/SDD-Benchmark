# Data Model: Plugin Catalog & Self-Service Plugin Requests

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Entities come from the spec's *Key Entities* section and the functional requirements. Storage follows research decision D10. Field names are the logical names used in this document; Java names follow the repository's conventions when implemented.

## Settings (`CatalogSettings`)

Stored in `$JENKINS_HOME/plugin-catalog/settings.xml`.

| Field | Type | Rules |
|---|---|---|
| `enabled` | boolean | Default `false` (FR-042). Turning it on writes an audit record and, on first enable, creates one *Pinned* entry per installed plugin (FR-001). |
| `maintenanceWindow` | cron string, optional | Five-field cron (FR-024). Empty means no schedule; queued actions wait for **Apply now** (acceptance scenario US2-1). Validated with `CronTabList.create`. |
| `allowedHosts` | list of host names, optional | Empty means any reachable host (spec Assumptions). If set, source URLs must use a listed host (R3). |
| `version` | long | Optimistic concurrency token. |

## Catalog Entry (`CatalogEntry`)

| Field | Type | Rules |
|---|---|---|
| `id` | string | Unique. Generated. |
| `pluginId` | string | Required; unique among entries. The plugin's short name. |
| `policy` | enum `PINNED`, `LATEST_PATCH`, `LATEST` | `LATEST` may be set only by administrators (FR-004). |
| `pinnedVersion` | string | Required when `policy = PINNED`; forbidden otherwise. |
| `notes` | text | Optional. |
| `addedBy` | user id | Required. |
| `addedAt` | timestamp | Required. |
| `originRequestId` | request id | Optional; set when the entry was created by an approval (FR-002, FR-005). |
| `resolutionState` | enum `OK`, `POLICY_CANNOT_BE_RESOLVED` | Derived at read time from `VersionResolver` (spec edge case). Shown on the Catalog page. |
| `version` | long | Optimistic concurrency token (spec edge case: concurrent edits). |

**Relationships**: One entry per `pluginId`. An entry may come from at most one request. Removing an entry does not uninstall the plugin (FR-003).

**Validation**: Policy changes on an existing entry do not happen through approval (FR-005).

## Version Policy (`VersionResolver`)

A pure function of `(policy, pinnedVersion or installedVersion, versions known to the site)`:

- `PINNED`: resolves to `pinnedVersion` when the site lists it; otherwise the action fails with *Failed — version not on site*.
- `LATEST_PATCH`: the newest listed version sharing major and minor with the pinned or installed version. If the version string has no readable major and minor (for example `760.v1`), the entry is treated as `PINNED` and flagged (`POLICY_CANNOT_BE_RESOLVED`).
- `LATEST`: the newest listed version, regardless of major or minor. Administrator-only.

**Known versions** come from the sources in research D2. In v1 this is the version the site currently publishes (R1).

## Catalog Request (`CatalogRequest`)

| Field | Type | Rules |
|---|---|---|
| `id` | sequential integer | Assigned at filing. |
| `requester` | user id | Required; set at filing and never changed. |
| `pluginId` | string | Required unless a `sourceUrl` is given (spec edge case). |
| `requestedVersion` | string, optional | |
| `requestedPin` | boolean | If true, approval creates a *Pinned* entry (FR-005). |
| `sourceUrl` | string, optional | `http` or `https` only (FR-016). |
| `preview` | `SourceUrlPreview` | Parsed details or error details, refreshed on every filing or edit of the source URL (FR-014, FR-015). |
| `justification` | text | Required. Editable by the requester (FR-018). |
| `status` | enum `PENDING`, `APPROVED`, `REJECTED` | See transitions below. |
| `approvals` | list of `{ user, at }` | At most one per user. The requester cannot approve (spec: Approval independence). |
| `rejection` | `{ user, at, comment }` | Required on rejection (FR-021). |
| `history` | list of `HistoryEvent` | Every edit, approval, rejection and status change (FR-018, US5-6/7). |
| `version` | long | Optimistic concurrency token. |

**Transitions**:
- `PENDING` → `APPROVED`: a second approval from a different user who is not the requester, by a user with `Plugins/Install` or `Overall/Administer`. Approval creates the catalog entry (or keeps the existing policy), then queues the action (FR-005, FR-022).
- `PENDING` → `REJECTED`: a reviewer rejects with a comment (FR-021). Terminal.
- `APPROVED` or `REJECTED` → any state: not allowed. A rejected request is never reopened (FR-021).

**Edit rules**:
- Justification-only edit: keeps `approvals` (FR-019; US5-6).
- Edit of `pluginId`, `requestedVersion` or `sourceUrl`: clears `approvals`, status returns to `PENDING`, and the change is in `history` (FR-019; US5-7).

**Approved but already installed**: if the requested version equals the installed version, the request closes as *Already installed*, and the entry is still created (spec edge case).

## Source URL Preview (`SourceUrlPreview`)

| Field | Type | Rules |
|---|---|---|
| `state` | enum `OK`, `FAILED` | `FAILED` sets the request to *Preview failed* but does not block filing (FR-015). |
| `pluginId`, `version`, `requiredCore`, `dependencies`, `sizeBytes` | | Present when `state = OK` (FR-014). |
| `httpStatus`, `contentType`, `bodyPrefix` | | Present when `state = FAILED`. `bodyPrefix` is at most 2 KB (FR-015). |
| `errorKind` | enum `TIMEOUT`, `TOO_LARGE`, `UNSUPPORTED_SCHEME`, `UNRECOGNISED` | Optional. |
| `fetchedAt` | timestamp | |

## Private Update Site (`PrivateUpdateSite`)

Extends the existing update center site model and is persisted in the same site list as other sites.

| Field | Type | Rules |
|---|---|---|
| `id` | string | Unique. |
| `displayName` | string | Required. |
| `metadataUrl` | URL | `http` or `https` (FR-006). |
| `signingCertificatePem` | text | Required; the metadata must be signed by this certificate (FR-007). |
| `accessToken` | `Secret`, optional | Never displayed after save; never logged (FR-011). |
| `tokenParameterName` | string | Default `token` (FR-006). |
| `owner` | user id | Registering Steward; used for edit and delete rules (FR-010, FR-039). |
| `createdAt` | timestamp | |
| `position` | integer | Order in the site list; the first site wins a plugin (FR-008). |
| `lastTest` | `{ at, pluginCount, signatureOk, message }` | Result of the last **Test connection** (FR-009). |
| `status` | enum `OK`, `AUTHENTICATION_FAILED`, `SIGNATURE_MISMATCH`, `UNREACHABLE` | Shown on the Sites page. |

**Rules**: Deleting a site does not uninstall its plugins (FR-010). Existing custom update sites keep working and their position; administrators can convert one to a private site (FR-012).

## Catalog Action / Queue Entry (`CatalogAction`)

| Field | Type | Rules |
|---|---|---|
| `id` | sequential integer | |
| `pluginId` | string | Required. |
| `kind` | enum `INSTALL`, `UPGRADE`, `ROLLBACK` | |
| `targetPolicy` | `CatalogEntryPolicy` or rollback target | |
| `resolvedVersion` | string | Set when the window resolves the action (FR-034). |
| `site` | site id | Set when resolved. |
| `downloadUrl` | URL | Set when resolved. |
| `sha256` | hex string | Set when resolved (FR-034). |
| `queuedBy` | user id | Required. |
| `requestId` | request id, optional | Set when the action came from an approval. |
| `status` | enum `QUEUED`, `RUNNING`, `INSTALLED`, `SKIPPED_SECURITY_WARNING`, `FAILED_CHECKSUM_MISMATCH`, `FAILED_SITE_UNREACHABLE`, `FAILED_OTHER`, `SUPERSEDED`, `COMPLETED`, `CANCELLED` | See transitions below. |
| `advisoryUrl` | URL, optional | Set for *Skipped — security warning* (FR-027). |
| `queuedAt`, `startedAt`, `finishedAt` | timestamps | |
| `windowId` | string, optional | The window run that handled it. |

**Transitions**:
- `QUEUED` → `RUNNING` when a window (scheduled or *Apply now*) starts.
- `RUNNING` → `INSTALLED` or `COMPLETED` on success; `SKIPPED_SECURITY_WARNING` when the resolved version has an active warning; `FAILED_*` on the matching failure (FR-027, FR-028, spec edge cases).
- `QUEUED` → `SUPERSEDED` when two approved requests for one plugin are queued and only the highest-precedence version runs (spec edge case).
- `QUEUED` → `CANCELLED` when an administrator removes the entry before the window (US6-4).
- A failed site or checksum does not change the installed version (FR-028, edge case).

**Retention**: Terminal actions are kept for 400 days (FR-036).

## Maintenance Window Run

Not persisted as its own table. Each run is recorded through its actions' `windowId` and through audit records (`window started`, `window finished`, FR-037).

## Audit Record (`CatalogAuditRecord`)

Appended as one JSON line to `audit.log`.

| Field | Type | Rules |
|---|---|---|
| `at` | timestamp | Required (FR-037). |
| `actor` | user id, or `system` for scheduled windows | Required. |
| `eventType` | enum (see below) | Required. |
| `subjectType` | enum `ENTRY`, `REQUEST`, `SITE`, `ACTION`, `WINDOW`, `SETTINGS` | Required. |
| `subjectId` | string | Required. |
| `outcome` | string | Required for result events. |

**Event types (FR-037)**: `CATALOG_ENABLED`, `CATALOG_DISABLED`, `ENTRY_ADDED`, `ENTRY_EDITED`, `ENTRY_REMOVED`, `REQUEST_FILED`, `REQUEST_EDITED`, `REQUEST_APPROVED`, `REQUEST_REJECTED`, `SITE_ADDED`, `SITE_EDITED`, `SITE_DELETED`, `SITE_REORDERED`, `ACTION_QUEUED`, `WINDOW_STARTED`, `WINDOW_FINISHED`, `ACTION_RESULT`, `SETTINGS_CHANGED`.

**Rules**: Never includes the token or the token parameter value (FR-011). Retained for 400 days (R2).

## Relationships at a glance

```text
CatalogSettings (1)
CatalogEntry (0..n) ── originRequestId ──> CatalogRequest (0..n)
CatalogRequest (1) ── produces at most one ──> CatalogEntry
CatalogRequest (1) ── queues 0..n ──> CatalogAction (n)
CatalogEntry (1) ── resolved by ──> VersionResolver ── reads ──> UpdateSite (existing) / PrivateUpdateSite
CatalogAction (n) ── installed from ──> UpdateSite or PrivateUpdateSite
PrivateUpdateSite ── extends ──> hudson.model.UpdateSite (existing)
AuditRecord (n) ── references ──> any subject above
```
