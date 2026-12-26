# Contract: Web Pages and Endpoints

All addresses are relative to the Jenkins root URL. The feature is served by the root action `plugin-catalog`.

## Common rules

- **Permissions** (FR-008): `Read` = Overall/Read; `User` = signed-in, non-anonymous user with Overall/Read; `Install` = Plugins/Install; `Admin` = Overall/Administer; `SystemRead` = Overall/SystemRead. `Admin` implies `Install`. Nothing implies `Install` except `Admin`; `Install` implies nothing.
- Every state-changing endpoint is `POST` only, crumb-protected, and performs its own permission check; hiding a control is never the only protection. A refused call returns `403` (or the sign-in redirect for anonymous callers).
- Every state-changing endpoint additionally requires an identifiable signed-in user, even for holders of the listed permission.
- While the catalog is off, every state-changing endpoint except the settings form returns `409` with the message "The plugin catalog is turned off"; read pages stay available and show that banner (FR-001, FR-050).
- All user- and remote-supplied text is output through Jelly escaping; no endpoint returns fetched remote content as a document of its own (FR-052).
- No response, in any format, contains a site token or an address with user-info or a query string (FR-024).
- Conflicts (stale revision, already decided request, a window already running) return `409` and re-display the current state.

## Pages (GET)

| Address | Permission | Content |
|---|---|---|
| `plugin-catalog/` | Read | Catalog entries: plugin, installed version, policy, source, notes, status notices. Install / Upgrade / Roll back controls only with `Install`; add / edit / remove only with `Admin`. |
| `plugin-catalog/queue/` | Read | Queued, running and blocked actions (FR-045). **Apply now** only with `Admin`; cancel only with `Install`. |
| `plugin-catalog/queue/api/json` | Read | Machine-readable queue, see [queue-api.md](./queue-api.md). |
| `plugin-catalog/history/` | Read | Completed actions of the last 400 days. |
| `plugin-catalog/requests/` | Read | Request list with status filter. |
| `plugin-catalog/requests/new` | User | Request form (anonymous → sign-in). |
| `plugin-catalog/requests/<n>/` | Read | Request detail: plugin, version, source, dependencies and their sources, security warnings, notices (source change, policy conflict, replaces installed plugin), approvals, history. Diagnostic excerpt only for requester, `Install`, `Admin`, `SystemRead`; others see "preview failed". |
| `plugin-catalog/requests/<n>/export` | requester, `Install`, `Admin`, `SystemRead` | Download, see [request-export.md](./request-export.md). |
| `plugin-catalog/sites/` | Read | Sites in order: name, address (redacted), owner, certificate subject / thumbprint / validity, "token set: yes/no", state. Never the token. |
| `plugin-catalog/sites/<id>/configure` | owner with `Install`, `Admin` (read-only for `SystemRead`) | Site form. Token field is always empty; shows only whether a token is stored. |
| Manage Jenkins → Security, section "Plugin catalog" | Admin (read-only for `SystemRead`) | On/off, maintenance window, allowed internal hosts, maximum plugin size. |

## Catalog actions (POST)

| Address | Permission | Parameters | Result |
|---|---|---|---|
| `plugin-catalog/entries/create` | Admin | `pluginId`, `sourceKind`, `siteId`, `policy`, `version`, `notes` | Entry added; `409` if the id already has one. |
| `plugin-catalog/entry/<pluginId>/update` | Admin | `sourceKind`, `siteId`, `policy`, `version`, `notes` | Entry edited; blocked queue entries re-evaluated. |
| `plugin-catalog/entry/<pluginId>/delete` | Admin | — | Entry removed, open queue entries cancelled, plugin untouched. |
| `plugin-catalog/entry/<pluginId>/install` | Install | — | Queue entry `INSTALL`; `409` if already installed or already queued. |
| `plugin-catalog/entry/<pluginId>/upgrade` | Install | — | Queue entry `UPGRADE`; clears the entry's excluded version. |
| `plugin-catalog/entry/<pluginId>/rollback` | Install | `version` (only when no previous version is kept), `now` (boolean) | Queue entry `ROLLBACK`; with `now=true` it runs at once and a safe restart follows. `409` with advisory link when the target has an active security warning. |
| `plugin-catalog/queue/<id>/cancel` | Install | — | `QUEUED` or `BLOCKED` → `CANCELLED`; otherwise `409`. |
| `plugin-catalog/queue/applyNow` | Admin | — | Starts a window run; `409` if one is running. |

There is no endpoint for uninstalling, uploading a plugin file, or installing a plugin without an entry.

## Request actions (POST)

| Address | Permission | Parameters | Result |
|---|---|---|---|
| `plugin-catalog/requests/create` | User | `kind`, `pluginId`, `siteId` or `link`, `version`, `pin`, `justification` | New `PENDING` request; for links the preview runs within 20 s. `429` when the per-user fetch limit is reached. |
| `plugin-catalog/requests/<n>/update` | requester only | `revision` + same fields; `chosenPluginId` for a previewed listing | Edit recorded; approvals cleared when installable content changed; link re-fetched when the link changed. |
| `plugin-catalog/requests/<n>/refreshPreview` | requester only | `revision` | Re-fetch; clears approvals if the result identifies a different plugin, version or content. |
| `plugin-catalog/requests/<n>/approve` | Install | `revision` | Approval recorded once per user; second distinct approver completes the request. `409` on stale revision, missing fingerprint, failed preview or non-pending request. |
| `plugin-catalog/requests/<n>/reject` | Install | `revision`, `comment` (required) | `REJECTED`; `400` without a comment. |

## Site actions (POST)

| Address | Permission | Parameters | Result |
|---|---|---|---|
| `plugin-catalog/sites/create` | Install | `displayName`, `address`, `certificate`, `token`, `tokenParameterName` | Site added at the end of the order, caller is owner. |
| `plugin-catalog/sites/<id>/update` | owner with `Install`, Admin | same; empty `token` keeps the stored one, `removeToken` clears it; Admin may also set `owner` | Applied; or `CHANGE_PENDING` per the data model. |
| `plugin-catalog/sites/<id>/confirmChange` | `Install` or Admin, and not the proposer | — | Pending change applied. |
| `plugin-catalog/sites/<id>/discardChange` | proposer, Admin | — | Pending change dropped. |
| `plugin-catalog/sites/<id>/delete` | owner with `Install`, Admin | — | Site removed. |
| `plugin-catalog/sites/<id>/move` | owner with `Install`, Admin | `direction` = `up` / `down`, or `position` | New order. |
| `plugin-catalog/sites/<id>/testConnection` | owner with `Install`, Admin | optional unsaved form values | JSON `{ "plugins": <count>, "signature": "valid" \| "invalid" \| "not-checked", "error": null \| "unreachable" \| "timeout" \| "not-a-listing" \| "http-error" \| "not-permitted" }`. Nothing else from the response. |
| `plugin-catalog/sites/convert` | Admin | `updateCenterSiteId`, `certificate` | **Manage as private site**: creates a site from an existing Update Center site and removes that one from the Update Center. |

## Form validation (POST, no state change)

| Address | Permission | Purpose |
|---|---|---|
| `plugin-catalog/requests/searchPlugins?q=` | User | Plugins offered by the Update Center and by active private sites: id, title, newest version, sites offering it in site order. |
| `descriptorByName/jenkins.plugins.catalog.PluginCatalogConfiguration/checkMaintenanceWindow` | Admin | Validates the schedule, shows the next run time. |
| `plugin-catalog/sites/checkCertificate` | Install | Parses a PEM certificate; returns subject, thumbprint, validity. |

## Unchanged surfaces

`pluginManager/*` and `updateCenter/*` keep their current behaviour and permission checks (FR-007). Holding only Plugins/Install gives no access to them.
