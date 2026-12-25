# Contract: Pages and HTTP actions

All paths are relative to the Jenkins root URL. Conventions that apply to every row:

- Every state-changing action is `POST` only (`@RequirePOST`/`@POST`) and needs a crumb, as everywhere in Jenkins. A `GET` on such a path changes nothing.
- The permission in the table is checked on the server for the page **and** for any machine-readable form of the same data or action (FR-007). Missing permission gives `403`; an anonymous user is sent to sign-in.
- While the catalog is off, every action below except the settings form answers `409` with "The plugin catalog is turned off" and changes nothing; pages remain readable to administrators and auditors.
- "Signed-in" means not anonymous, even where anonymous holds Overall/Read (FR-009).
- "Steward" means Plugins/Install (implied by Overall/Administer). "Admin" means Overall/Administer. "Auditor" means Overall/SystemRead.
- No response of any endpoint contains a site access token or an address with credentials (FR-012).
- Validation failures return the form with a field error (or `400` for direct calls) and change nothing.

## Settings (Manage Jenkins → Security, section "Plugin catalog")

Part of the existing security configuration form (`/manage/configureSecurity/`), which already requires Admin to submit and is readable by Auditor.

| Field | Rule |
|---|---|
| Enable plugin catalog | Checkbox. First enable seeds entries (FR-002). |
| Maintenance window | Text area, Jenkins schedule syntax with optional `TZ=` line; validated on the fly at `descriptorByName/jenkins.plugincatalog.PluginCatalogConfiguration/checkMaintenanceWindow` (Admin), which also reports the next due time. |
| Hosts allowed for link previews | One host or `host:port` per line. |

## Catalog

| Method | Path | Who | Result |
|---|---|---|---|
| GET | `/plugin-catalog/` | Overall/Read | Entries: plugin, installed version, policy, source (or "source missing"), notes, added by/at, request link, dependency marker, held-back version; next window due. |
| GET | `/plugin-catalog/api/json` | Overall/Read | Same data. |
| POST | `/plugin-catalog/entry/{pluginId}/install` | Steward | Queues `INSTALL`; redirects to queue. `409` if entry has no usable source. |
| POST | `/plugin-catalog/entry/{pluginId}/upgrade` | Steward | Queues `UPGRADE`; clears the rollback hold. |
| POST | `/plugin-catalog/entry/{pluginId}/rollback` | Steward | Parameters: optional `version` (required when no kept previous version). Queues `ROLLBACK`. Refused with advisory link if the target has an active warning (FR-041). |
| POST | `/plugin-catalog/entry/{pluginId}/rollbackNow` | Steward | As above, then runs it immediately followed by a safe restart. |
| GET | `/plugin-catalog/entry/{pluginId}/rollbackVersions` | Steward | Older versions the entry's source lists. |
| GET | `/plugin-catalog/newEntry`, `/plugin-catalog/entry/{pluginId}/configure` | Admin (read: Auditor) | Form: plugin, policy, pinned version, source, notes. States explicitly when the chosen source replaces a build supplied from elsewhere (FR-016). |
| POST | `/plugin-catalog/createEntry`, `/plugin-catalog/entry/{pluginId}/configSubmit` | Admin | Adds or edits an entry. |
| POST | `/plugin-catalog/entry/{pluginId}/doDelete` | Admin | Removes the entry; cancels its queued actions; uninstalls nothing. |
| POST | `/plugin-catalog/applyNow` | Admin | Starts a window run now; `409` if one is running. |

There is no endpoint that installs a plugin without a catalog entry (US1 scenario 7).

## Requests

| Method | Path | Who | Result |
|---|---|---|---|
| GET | `/plugin-catalog/requests/` | Overall/Read | List: number, plugin, requester, status, approvals count. |
| GET | `/plugin-catalog/requests/new` | Signed-in + Overall/Read | Form: search plugin on registered sites, optional version, pin option, source (proposed by site order), or a link; justification. |
| GET | `/plugin-catalog/requests/search?q=` | Signed-in + Overall/Read | Plugins offered by registered, verified sites: id, title, newest version, sites offering it in site order. |
| POST | `/plugin-catalog/requests/create` | Signed-in + Overall/Read | Creates a *Pending* request; starts the link preview if a link was given. Refuses links with user-info, non-web schemes, blank justification. |
| GET | `/plugin-catalog/requests/{n}/` | Overall/Read | Plugin, version that would be installed, dependencies, active warnings (plugin and dependencies), source, already installed / already in catalog, replacement notice, preview, approvals, history. "Changed after earlier approvals" notice when approvals were cleared. The preview excerpt appears only for the requester, Steward, Admin, Auditor (FR-024). |
| GET | `/plugin-catalog/requests/{n}/api/json` | Overall/Read | Same data, same omission of the excerpt. |
| POST | `/plugin-catalog/requests/{n}/edit` | Requester only, while *Pending* | Changes plugin, version, pin, source, link, justification; history records old and new values; approvals cleared unless only the justification changed. |
| POST | `/plugin-catalog/requests/{n}/choosePlugin` | Requester only | Picks one plugin from an update-site file link. |
| POST | `/plugin-catalog/requests/{n}/refreshPreview` | Requester only | Fetches the link again. |
| POST | `/plugin-catalog/requests/{n}/approve` | Steward | Adds the caller's approval once. With two valid approvals: *Approved*, entry created or source changed, install queued. `409` if not *Pending* or the link preview is not successful. |
| POST | `/plugin-catalog/requests/{n}/reject` | Steward | Parameter `comment` required. Closes as *Rejected*. |
| GET | `/plugin-catalog/requests/{n}/export` | Steward, Auditor | `text/plain; charset=UTF-8`, `Content-Disposition: attachment; filename="plugin-request-{n}.txt"`: requester, requested content, every edit, approval, rejection and comment with user and time, outcome. |

## Sites

| Method | Path | Who | Result |
|---|---|---|---|
| GET | `/plugin-catalog/sites/` | Overall/Read | Sites in order: name, address (without credentials), owner, kind (private / existing), whether a token is set (yes/no only), last check result. Banner when signature checking is disabled controller-wide. |
| GET | `/plugin-catalog/sites/api/json` | Overall/Read | Same data. |
| GET | `/plugin-catalog/sites/new`, `/plugin-catalog/sites/{id}/configure` | Steward for new; owner or Admin for edit (read: Auditor) | Form: name, address, certificate (PEM), token (password field, never pre-filled), token parameter name. |
| POST | `/plugin-catalog/sites/create` | Steward | Registers a site owned by the caller. |
| POST | `/plugin-catalog/sites/{id}/configSubmit` | Owner, Admin | Edits. An empty token field keeps the stored token; a "remove token" checkbox clears it. |
| POST | `/plugin-catalog/sites/{id}/doDelete` | Owner, Admin | Deletes; entries keep pointing at it and show "source missing". |
| POST | `/plugin-catalog/sites/{id}/move` | Owner, Admin | Parameter `direction=up|down` or `position=<n>` among private sites. Used by drag-and-drop and by the Move up/Move down buttons. |
| POST | `/plugin-catalog/sites/{id}/test` (and `/plugin-catalog/sites/testNew` with form values) | Owner, Admin (Steward for a new site) | Fetches metadata; returns only: plugins found (number), signature result (matched / failed / not checked), and a short error category on failure. Never response content (FR-017). |
| POST | `/plugin-catalog/sites/convert` | Admin | Parameter `siteId` of an existing custom update-center site: creates the private site for it; the original stays in place (FR-019). |

## Queue and history

| Method | Path | Who | Result |
|---|---|---|---|
| GET | `/plugin-catalog/queue/` | Overall/Read | Queued, running and completed actions. Columns of FR-043. |
| GET | `/plugin-catalog/queue/api/json` | Overall/Read | See [queue-api.md](./queue-api.md). |
| GET | `/plugin-catalog/history/` | Overall/Read | Completed actions of the last 400 days and window runs. |
| POST | `/plugin-catalog/queue/{id}/cancel` | Steward who queued it, Admin | Cancels a *Queued* action. |

## Unchanged surfaces (regression contract)

- Every path under `/manage/pluginManager/` and `/manage/updateCenter/`: same permissions, same content, same behaviour, with the catalog on or off, and whatever private sites exist (FR-006, FR-016, SC-011).
- `/manage/updateCenter/api/json` and `site/*/api/json` never list private sites.
