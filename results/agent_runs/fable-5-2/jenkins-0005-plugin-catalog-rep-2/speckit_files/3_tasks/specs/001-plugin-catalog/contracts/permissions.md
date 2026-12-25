# Contract: Permission and configuration surface

## New permission

| Property | Value |
|---|---|
| Group | **Plugins** (`PermissionGroup` owned by `jenkins.plugincatalog.PluginCatalog`) |
| Name | **Install** |
| Id | `jenkins.plugincatalog.PluginCatalog.Install` |
| Implied by | Overall/Administer only |
| Implies | nothing |
| Relation to Overall/Manage | none in either direction |
| Scope | `PermissionScope.JENKINS` |
| Enabled | always (it has no effect while the catalog is off) |
| Description (shown where permissions are granted) | States that holders can queue installs, upgrades and rollbacks of catalog plugins, approve plugin requests and register private update sites; that this lets them cause plugin code to be installed on the controller; and that it should be granted only to users trusted accordingly. |

## Access matrix (enforced in handlers; FR-009)

| Action | Read | SystemRead | Install | Admin |
|---|:-:|:-:|:-:|:-:|
| View catalog, sites, queue, history | ✔ | ✔ | ✔ | ✔ |
| File a request; view and edit own pending request | ✔ | ✔ | ✔ | ✔ |
| View all requests, previews, history; export | | ✔ | ✔ | ✔ |
| Approve / reject a request | | | ✔ | ✔ |
| Register a site; edit, delete, move own site; Test connection | | | ✔ | ✔ |
| Confirm another user's site change | | | ✔ | ✔ |
| Edit / delete any site; reorder all; reassign; convert existing site | | | | ✔ |
| Queue install, upgrade, rollback; Roll back now | | | ✔ | ✔ |
| Add / edit / remove entries; change policy or source | | | | ✔ |
| Maintenance window; Apply now; catalog on/off; allowed source hosts | | | | ✔ |
| Anything under Manage Jenkins → Plugins, `/pluginManager/`, `/updateCenter/` | | (as today) | | ✔ (unchanged) |

Columns are permissions, not roles: "SystemRead" means holding Overall/SystemRead in addition to Overall/Read. A user needs Overall/Read for anything under `/plugin-catalog/`.

Additional rules:

- Approvals count only from real authenticated users; anonymous and SYSTEM cannot approve.
- "Own" site means `owner` equals the current user **and** the user currently holds Install.
- Only the requester edits a request; administrators cannot.

## Configuration (declarative form, for configuration-as-code)

Descriptor `jenkins.plugincatalog.PluginCatalogConfiguration`, symbol `pluginCatalog`, category Security.

| Property | Type | Default |
|---|---|---|
| `enabled` | boolean | `false` |
| `maintenanceWindow` | String (Jenkins cron syntax, optional `TZ=` line) | empty (no window) |
| `allowedSourceHosts` | list of String | empty |
| `entries` | list of `{pluginId, policy, pinnedVersion, siteId, notes}` | empty |
| `sites` | list of `{id, displayName, url, certificatePem, token, tokenParameter, versionListingUrl, owner}` | empty |
| `siteOrder` | list of site ids | private sites in registration order, then existing sites |

Entries, sites and their order set through this descriptor are administrator actions and are attributed to the configuring user (or SYSTEM when loaded at startup).

## System properties (startup, administrator-only)

| Property | Default | Effect |
|---|---|---|
| `hudson.model.DownloadService.noSignatureCheck` (existing) | `false` | Disables signature checks for all sites as today; the catalog shows a notice while set |
| `jenkins.plugincatalog.maxSourceUrlPluginBytes` | 104857600 | Cap for a plugin file downloaded at install time from a previewed metadata source URL that lists no size |
| `jenkins.plugincatalog.maxVersionListingBytes` | 134217728 | Cap for a site's version listing |

The 5 MB preview limit, the 2 KB excerpt limit, the 20-second preview deadline and the 400-day history retention are fixed by the specification and are not configurable.
