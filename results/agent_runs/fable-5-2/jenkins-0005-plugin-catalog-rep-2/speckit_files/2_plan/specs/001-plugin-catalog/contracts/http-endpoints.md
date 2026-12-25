# Contract: Web pages and actions

All paths are relative to the Jenkins root URL. Permission names: **Read** = Overall/Read, **SystemRead** = Overall/SystemRead, **Install** = Plugins/Install, **Admin** = Overall/Administer (which implies Install).

## Rules that apply to every row

1. While the catalog is off, everything under `/plugin-catalog/` answers `404` to everyone and no action takes effect. The on/off switch itself is on the security configuration page.
2. Every `POST` requires a CSRF crumb (core behaviour) and performs its permission check in the handler; views only hide controls.
3. A failed permission check answers `403` (or the login redirect for anonymous users), using `AccessControlled.checkPermission`.
4. No response, redirect target, error message or validation message contains a site token, URL user-info, or a source-URL credential. Locations are always shown in redacted form.
5. Values that originate from fetched content or user text are output as escaped text only.
6. "View all requests" = Install, Admin or SystemRead.

## Pages (GET)

| Path | Shows | Who |
|---|---|---|
| `/plugin-catalog/` | Catalog entries: plugin, installed version, policy, source site, notes, added by/at, originating request, flags (dependency, vulnerable, source unavailable, rollback hold) and the controls the viewer may use | Read |
| `/plugin-catalog/sites/` | Ordered list of private and existing sites: name, redacted address, owner, last refresh result, pending change; notice when signature checking is disabled controller-wide | Read |
| `/plugin-catalog/sites/new` | Registration form | Install |
| `/plugin-catalog/sites/{siteId}/configure` | Edit form; token field is always empty | site owner with Install, or Admin |
| `/plugin-catalog/requests/` | Own requests; all requests for those who can view all | Read |
| `/plugin-catalog/requests/new` | Request form (site plugin or source URL) | Read |
| `/plugin-catalog/requests/{id}/` | Request detail: plugin, version to be installed, dependencies, active warnings, source, same-id notices (installed / in catalog / on other sites / other open requests), "changed since approval" notice, preview, history | requester, or view all |
| `/plugin-catalog/requests/{id}/export` | `application/json` attachment with the request and its full history (no credential, no excerpt unless the caller may see it) | view all |
| `/plugin-catalog/queue/` | Queued, running and recently completed actions | Read |
| `/plugin-catalog/history/` | Completed actions and window runs of the last 400 days | Read |
| `/manage/configureSecurity/` (existing) | New section **Plugin catalog**: enabled, maintenance window (cron), allowed source hosts | Admin (existing check) |

Another user's request detail answers `404` to a user who is neither the requester nor able to view all requests, so request ids do not reveal content.

## Actions (POST)

### Catalog

| Path | Parameters | Effect | Who |
|---|---|---|---|
| `/plugin-catalog/addEntry` | `pluginId`, `policy`, `pinnedVersion?`, `siteId`, `notes` | Create entry | Admin |
| `/plugin-catalog/entry/{pluginId}/configSubmit` | `policy`, `pinnedVersion?`, `siteId`, `notes` | Edit entry (policy, source, notes) | Admin |
| `/plugin-catalog/entry/{pluginId}/doDelete` | — | Remove entry, cancel its queued actions; plugin stays installed | Admin |
| `/plugin-catalog/entry/{pluginId}/install` | — | Queue install | Install |
| `/plugin-catalog/entry/{pluginId}/upgrade` | `version?` | Queue upgrade (may name the held-back version explicitly) | Install |
| `/plugin-catalog/entry/{pluginId}/rollback` | `version?`, `now?` | Queue rollback to the retained version, or to a listed `version` when none is retained; `now=true` runs only this action and then a safe restart | Install |
| `/plugin-catalog/applyNow` | — | Start a run immediately; `409` if one is in progress | Admin |

`install`, `upgrade` and `rollback` answer `404` when the plugin has no catalog entry and `409` with a reason when refused (for example a rollback target with an active warning, with the advisory link).

### Sites

| Path | Parameters | Effect | Who |
|---|---|---|---|
| `/plugin-catalog/sites/create` | `displayName`, `url`, `certificatePem`, `token?`, `tokenParameter?`, `versionListingUrl?` | Register site, owner = caller, placed directly ahead of the Jenkins project's site | Install |
| `/plugin-catalog/sites/{siteId}/configSubmit` | same fields; `newToken?`, `clearToken?` | Edit; may create a pending change | owner with Install, or Admin |
| `/plugin-catalog/sites/{siteId}/doDelete` | — | Delete site; nothing uninstalled | owner with Install, or Admin |
| `/plugin-catalog/sites/{siteId}/move` | `direction=up\|down` | Move one position | owner with Install (own site), or Admin (any) |
| `/plugin-catalog/sites/reorder` | `order` (all site ids) | Set full order | Admin |
| `/plugin-catalog/sites/{siteId}/confirmChange` | — | Clear the pending change | Install and not the user who made the change, or Admin |
| `/plugin-catalog/sites/{siteId}/reassign` | `owner` | Change owner | Admin |
| `/plugin-catalog/sites/testConnection` | form fields, or `siteId` to use the stored token | Fetch metadata; answer **only** `{pluginCount, signature: valid\|invalid\|not-checked, message}` | Install |
| `/plugin-catalog/sites/convert` | `updateCenterSiteId`, `certificatePem` | "Manage as private site": move an existing custom site into the catalog | Admin |

Validation failures (`400` with a field message): duplicate name or address; address not `http`/`https`; token with a non-`https` address; unparsable, multiple, expired or not-yet-valid certificate; invalid token parameter name.

### Requests

| Path | Parameters | Effect | Who |
|---|---|---|---|
| `/plugin-catalog/requests/create` | `kind`, `pluginId?`, `version?`, `pinToVersion?`, `siteId?`, `sourceUrl?`, `selectedPlugin?`, `justification` | File request; for a source URL, fetch the preview (subject to rate limits) | Read |
| `/plugin-catalog/requests/{id}/configSubmit` | same fields | Edit a pending request | requester only |
| `/plugin-catalog/requests/{id}/refreshPreview` | — | Fetch the source URL again | requester only |
| `/plugin-catalog/requests/{id}/approve` | `contentRevision`, `comment?` | Record approval; `409` and no approval if the revision is not current or the request is not approvable | Install |
| `/plugin-catalog/requests/{id}/reject` | `comment` (required) | Close as rejected | Install |

### Form helpers

`/plugin-catalog/requests/searchPlugins?q=` (GET, Read) returns plugin id, title, newest version and listing sites for plugins offered by registered sites — metadata that is already public on those sites, never private-site tokens or addresses with credentials. Field validation endpoints (`doCheck*`) are `POST`, require the permission of the form they belong to, and never fetch a URL.

## Machine-readable

See [queue-api.md](./queue-api.md) for `/plugin-catalog/queue/api/json`. Other pages expose no remote API in this release beyond what Stapler's `Api` exports for the queue bean.
