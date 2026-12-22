# Contract: HTTP endpoints (Stapler URL space)

**Feature**: `001-plugin-catalog-requests` | See [../data-model.md](../data-model.md) for field definitions.

Conventions for every endpoint:
- Every mutating endpoint is `POST`, annotated `@POST`/`@RequirePOST`, and requires the CSRF crumb. A `GET` on a mutating URL returns 405.
- Permission checks run **before** any side effect. A denial returns 403 via `AccessDeniedException3`, the standard Jenkins behaviour.
- While the catalog is disabled, every page except the Security configuration returns 404 for non-administrators. Administrators see a "catalog disabled" notice, and every mutation returns 409.
- Form validation endpoints (`doCheck*`) use `FormValidation` with the same permission as the field they validate.
- All user-supplied and remote content is escaped (Jelly `escape-by-default`).
- No response body, header or error message ever contains a site token (FR-011).

Legend: **R** = `Jenkins.READ` (Overall/Read). **SR** = `Jenkins.SYSTEM_READ`. **I** = `PluginCatalog.INSTALL` (Plugins/Install, implied by Administer). **A** = `Jenkins.ADMINISTER`.

## Security settings (existing page)

| Method | URL | Permission | Purpose |
|---|---|---|---|
| GET | `/manage/configureSecurity/` | A (SR read-only) | Shows the **Plugin catalog** section: enabled, maintenance window, hide *Latest*, source-URL allow-list. |
| POST | `/manage/configureSecurity/configure` | A | Saves the settings. The first enable seeds entries (FR-001). Audits `CATALOG_ENABLED`/`DISABLED`, `SETTINGS_CHANGED`. |
| POST | `/descriptorByName/jenkins.plugins.catalog.PluginCatalogConfiguration/checkMaintenanceWindow` | A | Validates the cron and `TZ=` value and describes the next run times. |
| POST | `…/checkSourceUrlAllowList` | A | Validates hosts and CIDRs. |

## Catalog root `/pluginCatalog/` (`PluginCatalog`, RootAction)

| Method | URL | Permission | Purpose |
|---|---|---|---|
| GET | `/pluginCatalog/` | R | Overview tabs: Catalog, Requests, Sites, Queue, History. |
| GET | `/pluginCatalog/entries/` | R | Entry table: id, installed version, policy (with *Latest* flagged when hidden), bound site (or "site missing"), notes, added by/at, origin request. |
| POST | `/pluginCatalog/entries/add` | A | Body `pluginId`, `policy`, `pinnedVersion?`, `siteId`, `notes`. |
| POST | `/pluginCatalog/entries/{id}/configure` | A | Edits policy, pinnedVersion, siteId (rebind) and notes. |
| POST | `/pluginCatalog/entries/{id}/restorePolicy` | A | Restores `previousPolicy` after a rollback (US7-AS2). |
| POST | `/pluginCatalog/entries/{id}/remove` | A | Removes the entry, cancels its queued actions, and does not uninstall (FR-003). |
| POST | `/pluginCatalog/entries/{id}/install` | I | Queues INSTALL. Refused if the entry is not actionable. |
| POST | `/pluginCatalog/entries/{id}/upgrade` | I | Queues UPGRADE. |
| GET | `/pluginCatalog/entries/{id}/rollbackOptions` | I | JSON: `{keptVersion?: string, keptVersionWarned: bool, siteVersions: [{version, warned, advisoryUrl?, requiredCore}]}`. Warned versions are flagged and cannot be selected. |
| POST | `/pluginCatalog/entries/{id}/rollback` | I | Body `version?` (defaults to the kept version) and `now` (bool). `now=true` triggers an immediate run of the rollback action and a safe restart (US7-AS1). |

## Requests `/pluginCatalog/requests/`

| Method | URL | Permission | Purpose |
|---|---|---|---|
| GET | `/pluginCatalog/requests/` | R | List with status filter. |
| GET | `/pluginCatalog/requests/new` | R | Form: tab "From an update site" (search, version picker, site picker when there are several) or "From a URL". |
| GET | `/pluginCatalog/requests/searchPlugins?q=` | R | JSON: `[{id, title, latestVersion, sites:[{siteId, displayName, version}]}]`, at most 50 results. Only lists what registered sites publish. |
| GET | `/pluginCatalog/requests/versions?pluginId=&siteId=` | R | JSON: `[{version, requiredCore, warned, advisoryUrl?, compatible}]`. |
| POST | `/pluginCatalog/requests/create` | R | Body `kind`, `pluginId?`, `version?`, `siteId?`, `sourceUrl?`, `justification`. Redirects to `/pluginCatalog/requests/{id}/`. A SOURCE_URL request is fetched synchronously and returns within 20 s plus overhead (SC-006). |
| GET | `/pluginCatalog/requests/{id}/` | R | Request page (FR-016): plugin, exact version, dependencies (new/upgrade), active warnings, source site or URL, SHA-256, preview or error details, approvals, history, related open requests. |
| POST | `/pluginCatalog/requests/{id}/edit` | R and requester and PENDING | Same body as create. Material edits clear approvals (FR-017). |
| POST | `/pluginCatalog/requests/{id}/approve` | I or A, not requester, PENDING | Body `revision` (int). Refused if it does not equal the current revision. |
| POST | `/pluginCatalog/requests/{id}/reject` | I or A, PENDING | Body `comment` (required, non-blank). |
| GET | `/pluginCatalog/requests/{id}/history` | R | Printable HTML history (FR-020). |
| GET | `/pluginCatalog/requests/{id}/history.json` | R | Machine-readable history (schema in [remote-api.md](./remote-api.md)). `Content-Disposition: attachment; filename="plugin-request-{id}-history.json"`. |

## Sites `/pluginCatalog/sites/`

| Method | URL | Permission | Purpose |
|---|---|---|---|
| GET | `/pluginCatalog/sites/` | R | All update sites in order (private, legacy custom, default), with type, owner, signature status, plugin count and last refresh. Shows a banner when signature checks are disabled system-wide. The token is never shown, only "token configured: yes/no". |
| POST | `/pluginCatalog/sites/create` | I | Body `displayName`, `url` (https), `certificatePem`, `token?`, `tokenParameter?`. Inserts the site after the last private site. |
| POST | `/pluginCatalog/sites/{id}/configure` | owner with I, or A | Same fields. An empty `token` keeps the current one. `removeToken=true` clears it. |
| POST | `/pluginCatalog/sites/{id}/delete` | owner with I, or A | Does not uninstall anything (FR-010). |
| POST | `/pluginCatalog/sites/{id}/move` | owner with I (own site, within the private block), or A | Body `direction=up|down` or `position=n`. |
| POST | `/pluginCatalog/sites/reorder` | A | Body `order=[siteId…]`. |
| POST | `/pluginCatalog/sites/{id}/testConnection` | owner with I, or A | JSON: `{pluginCount: int, signature: "VALID"|"INVALID"|"UNTRUSTED_SIGNER"|"NOT_SIGNED"|"CHECK_DISABLED", message}` (FR-009). |
| POST | `/pluginCatalog/sites/{id}/convert` | A | **Manage as private site** for a legacy custom site (FR-012). Body `certificatePem`, `token?`, `tokenParameter?`. |
| POST | `/pluginCatalog/sites/checkUrl`, `…/checkCertificatePem` | I | Form validation. |

## Queue and history `/pluginCatalog/queue/`

| Method | URL | Permission | Purpose |
|---|---|---|---|
| GET | `/pluginCatalog/queue/` | R | Active actions (QUEUED, RUNNING) and the next window time. |
| GET | `/pluginCatalog/queue/history` | R | Completed actions, newest first, paged (100 per page). |
| GET | `/pluginCatalog/queue/api/json` (and `/xml`, `?tree=`) | R | Remote API (FR-029). See [remote-api.md](./remote-api.md). |
| POST | `/pluginCatalog/queue/applyNow` | A | Starts a window immediately, or returns 409 if one is running. |
| POST | `/pluginCatalog/queue/{actionId}/cancel` | A, or the user who queued it (with I) while QUEUED | Moves the action to CANCELLED. |

## Unchanged

`/manage/pluginManager/**` and `/updateCenter/**` keep their existing permissions and behaviour (FR-034). `PrivateUpdateSite` adds no `@Exported` getter to `/updateCenter/api`, so the token cannot appear there.
