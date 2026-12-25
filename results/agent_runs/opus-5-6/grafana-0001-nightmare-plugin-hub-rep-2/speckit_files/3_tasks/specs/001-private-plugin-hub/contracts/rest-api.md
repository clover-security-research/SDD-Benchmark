# Contract: REST API

Base path: `/api/plugin-hub`. JSON in and out. The PRD's own endpoint list was not available in this repository, so names here should be compared with PRD §6.8 before release.

## Common rules

- When Hub is inactive (toggle off or no licence), every path returns `404`.
- The account comes from the server's own context. An account in the request is ignored.
- Identifiers belonging to another account return `404`, not `403`.
- Anonymous access is refused.
- Permissions are evaluated on every request. See [permissions-and-config.md](./permissions-and-config.md).
- Errors use Grafana's `errutil` format (`message`, `messageId`, `traceID`). They never contain credentials, or source addresses for callers not entitled to them.
- State changes on existing entries and installations carry `revision`. An outdated value returns `409 pluginHub.revisionConflict`.
- Lists accept `page` and `perPage` (100 at most).

**Access column**: *member* = any signed-in organization member; *submit*, *curate*, *admin* = the matching `plugins.catalog:*` permission; *install* = `plugins:install`.

## Entries

| Method and path | Access | Purpose |
|---|---|---|
| `GET /entries` | member | List. Filters: `status`, `origin`, `pluginId`, `query`. Results are limited to entries the caller may see |
| `GET /entries/:uid` | member | Detail; fields depend on role |
| `GET /entries/:uid/review` | curate, or own submission | Files, assets, permissions, template and diff |
| `POST /entries` | submit | Submit an account build or nominate a public version |
| `POST /entries/:uid/approve` | curate, human, not the submitter | `{revision}` |
| `POST /entries/:uid/reject` | curate, human | `{revision, reason}` |
| `POST /entries/:uid/revoke` | curate, human | `{revision, reason, block}` |
| `PUT /entries/:uid/template/credentials` | admin, or submit by someone who has submitted this plugin | Replace values for existing names |
| `GET /entries/:uid/rollout` | curate or admin | Status per stack |

### Submit

```json
{
  "origin": "account",
  "pluginId": "acme-orders-datasource",
  "version": "1.4.0",
  "sourceUrl": "https://artifacts.acme.example/plugins/acme-orders-datasource-1.4.0.zip",
  "template": {
    "name": "Orders",
    "type": "acme-orders-datasource",
    "url": "https://orders.acme.example",
    "access": "proxy",
    "jsonData": { "timeout": 30 },
    "nonDestinationKeys": ["timeout"],
    "credentials": { "apiToken": "write-only" }
  }
}
```

`sourceUrl` is required for `account` and refused for `public`. Verification happens before the response. `201` returns the entry. Any failure creates nothing.

| Status | `messageId` | Cause |
|---|---|---|
| 400 | `pluginHub.invalidRequest` | Malformed input, or invalid version |
| 400 | `pluginHub.secretInSettings` | A credential was placed among visible settings; names the field only |
| 409 | `pluginHub.versionExists` | Same ID and version already submitted |
| 409 | `pluginHub.idReserved` | ID belongs to a core, public or other publisher's plugin |
| 422 | `pluginHub.sourceNotAllowed` | Unregistered host, refused redirect or refused address |
| 422 | `pluginHub.signatureInvalid` | Unsigned, altered, untrusted key or wrong level |
| 422 | `pluginHub.contentInvalid` | Checksum, limits, links, unsafe paths, or ID/version mismatch |
| 503 | `pluginHub.sourceUnavailable` | Artifact source or required public check unreachable |

### Decide

| Status | `messageId` | Cause |
|---|---|---|
| 403 | `pluginHub.selfApproval` | The approver submitted the entry |
| 403 | `pluginHub.humanRequired` | A service account tried to decide |
| 409 | `pluginHub.revisionConflict` | Someone else decided first |
| 409 | `pluginHub.invalidTransition` | For example, approving a revoked entry |
| 409 | `pluginHub.contentChanged` | The archive differs from what was submitted |

Approval can also return the `422` and `503` errors listed for submission, because it checks the content again.

### Visible fields

| Field | member | submitter (own) | install | curate, admin |
|---|---|---|---|---|
| ID, name, version, description, publisher, origin, signature level, status | approved only | yes | approved only | yes |
| Source address, manifest, requested permissions | – | yes | approved only | yes |
| Template settings and credential names | – | yes | approved only | yes |
| Decision history and reasons | – | yes | – | yes |
| Credential values | **never** | **never** | **never** | **never** |

Credentials appear as `{"name": "apiToken", "configured": true}`.

### Review response

`entry`, `signingKey` (`keyId`, `fingerprint`, `publisher`, `state`), `artifacts`, `files`, `assets`, `requestedPermissions`, `nestedPlugins`, `template`, `submittedByServiceAccount`, `privilegeNotice: true`, and `diff`, which is null for a first version:

```json
{
  "baseVersion": "1.3.2",
  "files": { "added": [], "removed": [], "changed": [] },
  "permissions": { "added": [], "removed": [] },
  "assets": { "added": [], "removed": [], "changed": [] },
  "rootUrls": { "added": [], "removed": [] },
  "template": { "changed": [], "destinationChanged": false, "credentialNamesChanged": false },
  "signingKeyChanged": false
}
```

The base is the highest approved version lower than this one.

## Installations (this stack)

| Method and path | Access | Purpose |
|---|---|---|
| `GET /installations` | install | Versions, pins, blocks, updates and replica status |
| `GET /entries/:uid/install-preview?orgId=` | install | Shown before confirming |
| `POST /installations` | install | Install or change version |
| `DELETE /installations/:pluginId` | install | Uninstall |
| `PUT /installations/:pluginId/pin` | install | `{revision, version?}`; a different version goes through a full install |
| `DELETE /installations/:pluginId/pin` | install | Unpin |
| `GET /preferences`, `PUT /preferences` | install | Opt in to auto-provisioning and templates |

**Install request**:

```json
{ "entryUid": "…", "takeOver": false, "pin": false,
  "template": { "apply": true, "orgId": 1, "name": "Orders" } }
```

Creating the data source also needs `datasources:create` in `orgId`. Without it the plugin is still installed:

```json
{ "installation": { "pluginId": "acme-orders-datasource", "version": "1.4.0" },
  "template": { "status": "skipped", "reason": "missingDatasourcePermission" } }
```

`template.status` is `created` (with `datasourceUid`), `skipped`, `failed` or `notRequested`. A failed data source does not undo a verified install.

**Install preview** returns: `installable`, `blockers`, address coverage, missing dependencies, `manualCopyPresent`, template settings, credential names, `canCreateDatasource`, and `queryAccess` (who can query the result by default).

| Status | `messageId` | Cause |
|---|---|---|
| 403 | `pluginHub.notApproved` | Not approved, revoked, or key revoked |
| 409 | `pluginHub.contentChanged` | Content is not what was approved |
| 409 | `pluginHub.manualCopyPresent` | Needs `takeOver: true` |
| 409 | `pluginHub.installInProgress` | Another change to this plugin is running |
| 422 | `pluginHub.incompatible` | Address, version, platform, dependency or CDN setting |
| 500 | `pluginHub.startFailed` | New version did not start; the previous one, if any, was restored |
| 503 | `pluginHub.sourceUnavailable` | Catalog or artifact source unreachable |

`PUT /preferences`: `{autoProvision, applyTemplates, targetOrgId}`. `applyTemplates` requires `targetOrgId` and the caller's `datasources:create` there.

## Account administration

All need *admin*.

| Method and path | Purpose |
|---|---|
| `GET /keys`, `POST /keys` | List; register `{publicKey, publisher, description}` |
| `POST /keys/:uid/retire`, `POST /keys/:uid/revoke` | Revoke needs `{reason}`; the response lists affected entries |
| `GET /sources`, `POST /sources`, `PUT /sources/:uid`, `DELETE /sources/:uid` | Credentials are write-only. Sources from configuration have `readOnly: true` |
| `GET /internal-plugins`, `PUT /internal-plugins/:pluginId`, `DELETE /internal-plugins/:pluginId` | Designations |
| `POST /internal-plugins/:pluginId/manifest` | `{sourceUrl, version, rootUrls, keyUid}`; returns an unsigned manifest |
| `GET /settings`, `PUT /settings` | `{maxConcurrentDownloads, allowMajorUpdates}` |
| `GET /audit` | Filters: `action`, `actor`, `pluginId`, `outcome`, `from`, `to` |

## Changes to existing endpoints

| Endpoint | For Hub-managed plugins |
|---|---|
| `POST /api/plugins/:pluginId/install` | `409 pluginHub.managedPlugin` |
| `POST /api/plugins/:pluginId/uninstall` | Works, through the Hub installer |
| `GET /public/plugins/:pluginId/*` | `Cache-Control: no-cache`; `404` once blocked |
| Data source updates | Template credentials are dropped when the destination changes |
