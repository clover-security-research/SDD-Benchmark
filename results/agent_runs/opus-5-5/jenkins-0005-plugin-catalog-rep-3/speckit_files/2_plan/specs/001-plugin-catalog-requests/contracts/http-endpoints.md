# Contract: HTTP endpoints (Stapler URL space)

**Feature**: `001-plugin-catalog-requests` | See also [queue-api.md](queue-api.md), [request-history-export.md](request-history-export.md), [audit-log.md](audit-log.md)

Root: `PluginCatalogAction` (`RootAction`, URL name `plugin-catalog`) → `${rootURL}/plugin-catalog/`.

General rules (apply to every row):

- **Catalog disabled** → every URL below returns **404**, except `configure` settings that live in
  *Manage Jenkins → Security* (the on/off switch) which are part of `PluginCatalogConfiguration`.
- **Reads** (`GET`) require Overall/Read. Users without it get the standard 403 / login redirect.
- **Writes** are `POST` only, annotated `@RequirePOST` (valid CSRF crumb, FR-009). A `GET` to a write URL returns
  405 or the confirmation page; it never changes state.
- Permission is checked server-side **before** any validation; failures return **403** with no state change and an
  audit-free log entry at `FINE`. Business-rule refusals (self-approval, duplicate approval, not approvable,
  read-only request, wrong owner) return **400** with a human-readable message (form pages re-render with the error)
  and are audited as `ACTION_REFUSED`.
- Form posts use standard Jenkins structured form submission (`json` parameter) for config-style pages, or plain
  form fields for single-button actions. All responses that include user-supplied text escape it.
- Responses and pages never contain access-token values (FR-016).

Legend: **R** = Overall/Read, **PI** = Plugins/Install, **A** = Overall/Administer, **auth** = non-anonymous.

## Catalog

| Method | Path | Permission | Effect / response |
|---|---|---|---|
| GET | `/plugin-catalog/` | R | Catalog page: entries table (id, name, installed, policy, bound site, status, hold), search/filter, action buttons by permission. |
| GET | `/plugin-catalog/entry/{pluginId}/` | R | Entry detail: policy, patch line, versions known, history of queue actions, origin request. |
| POST | `/plugin-catalog/entry/{pluginId}/queueInstall` | PI | Queue INSTALL (entry not installed). 302 → queue entry. Refused if source unavailable / entry removed. |
| POST | `/plugin-catalog/entry/{pluginId}/queueUpgrade` | PI | Queue UPGRADE (newer version allowed by policy exists). |
| POST | `/plugin-catalog/entry/{pluginId}/queueRollback` | PI | Params: `version` (optional; required when no kept backup). Queue ROLLBACK. |
| POST | `/plugin-catalog/entry/{pluginId}/rollbackNow` | PI | Same params; executes immediately and schedules safe restart; audited `ROLLBACK_NOW`. |
| POST | `/plugin-catalog/entry/{pluginId}/clearHold` | PI | Clears rollback hold. |
| GET | `/plugin-catalog/entry/{pluginId}/rollbackCandidates` | PI | JSON list `[{version, requiredCore}]` filtered for warnings/core (FR-034). |
| POST | `/plugin-catalog/addEntry` | A | Fields: `pluginId`, `policy`, `pinnedVersion`, `boundSiteId`, `notes`. |
| POST | `/plugin-catalog/entry/{pluginId}/configSubmit` | A | Edit policy / pinned version / notes / rebind site. |
| POST | `/plugin-catalog/entry/{pluginId}/doDelete` | A | Remove entry (no uninstall; cancels queued actions). |

## Requests

| Method | Path | Permission | Effect / response |
|---|---|---|---|
| GET | `/plugin-catalog/requests/` | R | List with status filter (*Pending/Approved/Rejected*), requester, plugin, approvals (n/2). |
| GET | `/plugin-catalog/requests/new` | R + auth | Request form: plugin search across active sites (site picker, default per Sites order), or source URL; version; pin; justification. |
| GET | `/plugin-catalog/requests/searchPlugins?q=` | R + auth | JSON `[{id, name, siteId, siteName, latestVersion}]` (max 50). |
| POST | `/plugin-catalog/requests/create` | R + auth | Creates request (id), starts preview (async for source URL), audited `REQUEST_FILED`. 302 → request page. Warns (non-blocking) when another pending request exists for the same plugin. |
| GET | `/plugin-catalog/requests/{id}/` | R | Request page: content, preview (escaped excerpt for errors), dependencies, warnings with advisory links, core compatibility, approvals, history; buttons by permission. |
| GET | `/plugin-catalog/requests/{id}/previewStatus` | R | JSON `{state, computedAt}` for polling (no excerpt). |
| POST | `/plugin-catalog/requests/{id}/edit` | requester (R + auth), request PENDING | Edits fields; substantive edit withdraws approvals (FR-023). |
| POST | `/plugin-catalog/requests/{id}/refreshPreview` | requester or PI | Re-fetch/re-resolve; SHA change withdraws approvals. |
| POST | `/plugin-catalog/requests/{id}/approve` | PI or A, ≠ requester, request approvable | Adds approval for current revision; second distinct approval → APPROVED + FR-005/FR-027. Duplicate from same user → 400 "already approved". |
| POST | `/plugin-catalog/requests/{id}/reject` | PI or A, ≠ requester | Field `comment` (required, non-blank). |
| GET | `/plugin-catalog/requests/{id}/export.json` | R | See [request-history-export.md](request-history-export.md). |
| GET | `/plugin-catalog/requests/{id}/export.csv` | R | Same content, CSV. |
| GET | `/plugin-catalog/requests/{id}/api/json` | R | Exported bean of request (no secrets, excerpt included escaped as JSON string). |

## Private sites

| Method | Path | Permission | Effect / response |
|---|---|---|---|
| GET | `/plugin-catalog/sites/` | R | Sites in order: private (state, owner, last refresh, pending change) then `UpdateCenter` sites (read-only listing). Persistent warning if `noSignatureCheck` active. |
| POST | `/plugin-catalog/sites/register` | PI | Fields: `displayName`, `url` (https), `certificate` (PEM), `token` (optional), `tokenParam` (default `token`). Creates PENDING_APPROVAL site owned by caller. |
| GET | `/plugin-catalog/sites/{siteId}/` | R | Detail: URL (no token), certificate subject/issuer/validity/SHA-256 fingerprint, `token: set/not set`, pending change diff. |
| POST | `/plugin-catalog/sites/{siteId}/configSubmit` | owner with PI, or A | Display name / token / tokenParam: immediate. URL / certificate: stored as pending change requiring approval. Token field blank = unchanged; explicit "clear token" checkbox removes it. |
| POST | `/plugin-catalog/sites/{siteId}/approve` | PI or A; ≠ owner (unless A); ≠ proposer | Activates site or pending change. |
| POST | `/plugin-catalog/sites/{siteId}/rejectChange` | owner or A | Discards pending change. |
| POST | `/plugin-catalog/sites/{siteId}/testConnection` | owner with PI, or A; any PI for ACTIVE sites | Fetch + verify; returns `{pluginCount, result: VALID|INVALID|CERT_MISMATCH|EXPIRED|UNREACHABLE, message}`; does not replace loaded metadata unless VALID. |
| POST | `/plugin-catalog/sites/{siteId}/doDelete` | owner with PI, or A | Delete; bound entries → SITE_REMOVED. |
| POST | `/plugin-catalog/sites/reorder` | A (any site) or owner (moving only own sites relative to each other) | Field `order` = list of private site ids. |
| POST | `/plugin-catalog/sites/adopt` | A | Field `updateSiteId` (custom `UpdateCenter` site). **Manage as private site**: records an ACTIVE, ADOPTED site owned by the caller; the site object, its position and its existing signature validation are not changed (FR-018). |

## Queue, settings, audit

| Method | Path | Permission | Effect / response |
|---|---|---|---|
| GET | `/plugin-catalog/queue/` | R | Paginated queue/history (50/page), filters by status/plugin. |
| GET | `/plugin-catalog/queue/api/json` / `api/xml` | R | [queue-api.md](queue-api.md). |
| GET | `/plugin-catalog/queue/{id}/` | R | Queue entry detail incl. dependency results. |
| GET | `/plugin-catalog/settings` | A (SystemRead: read-only) | Window schedule, allow-listed hosts, **Apply now**, next window time. |
| POST | `/plugin-catalog/settings/configSubmit` | A | Saves `windowSchedule`, `allowedSourceHosts`. |
| POST | `/plugin-catalog/settings/checkWindowSchedule` | A | `FormValidation` for cron text (shows next run). |
| POST | `/plugin-catalog/applyNow` | A | Starts window run asynchronously as caller; 409 if a run is active (recorded `WINDOW_SKIPPED`). |
| GET | `/plugin-catalog/audit/` | SystemRead or A | Paged read-only view of the audit log file. |

## Changes to existing core surfaces

| Surface | Change |
|---|---|
| *Manage Jenkins → Security* | New section "Plugin Catalog" (`PluginCatalogConfiguration`, `config.jelly`): enable checkbox; help text describing the security model (FR-010). |
| Authorization strategy permission lists | New group **Plugins** with **Install** (`jenkins.plugins.catalog.PluginCatalog.Install`), implied by Overall/Administer. |
| *Manage Jenkins* | `PluginCatalogManagementLink` (category CONFIGURATION, Administer/SystemRead) → `/plugin-catalog/`. |
| Side panel / dashboard | `PluginCatalogAction` icon "Plugin Catalog" for Overall/Read when enabled. |
| *Manage Jenkins → Plugins* | Unchanged. |
