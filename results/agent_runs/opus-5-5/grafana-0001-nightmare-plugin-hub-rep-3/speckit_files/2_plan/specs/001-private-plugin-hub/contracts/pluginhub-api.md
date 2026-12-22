# API Contract: `pluginhub.grafana.app/v0alpha1`

The base path is `/apis/pluginhub.grafana.app/v0alpha1`. Errors use the standard Kubernetes `Status` object. These endpoints exist only when the `pluginHub` toggle is on and the license allows it. Otherwise they return `404` (FR-001). Field definitions are in [data-model.md](../data-model.md) and permissions in [rbac.md](./rbac.md).

Rules that apply to every endpoint:

- Objects from another account return `404 NotFound`, never `403` (FR-002).
- No response body, error message, or audit record ever contains a secure value (FR-062, SC-007).
- Standard `get`/`list`/`watch` are available on every kind for callers with the matching read permission.

## Account-scoped (cluster) resources

### CatalogEntry: `/catalogentries`

| Method & path | Permission | Behaviour |
|---|---|---|
| `GET /catalogentries[?labelSelector=pluginhub.grafana.app/plugin-id=X]` | `pluginhub.entries:read` | Lists private entries for the caller's account. |
| `GET /catalogentries/{name}` | `pluginhub.entries:read` | |
| `POST /catalogentries`, `PUT`, `PATCH`, `DELETE` | denied (`403`) to users | Objects are created only through `/submissions`, and status changes only through the transition routes. |
| `POST /submissions` (custom cluster route) | `pluginhub.entries:submit` | See below. |
| `GET /catalogentries/{name}/review` (subresource route) | `pluginhub.entries:read` | Returns the review payload, including the diff against the last approved version. |
| `POST /catalogentries/{name}/approve` | `pluginhub.entries:curate` | Valid only from `submitted`. `409` if the caller is the submitter (`reason: SelfApprovalForbidden`) or the state does not allow it. |
| `POST /catalogentries/{name}/reject` | `pluginhub.entries:curate` | Body `{ "reason": string (1..2000) }`. Valid only from `submitted`. |
| `POST /catalogentries/{name}/revoke` | `pluginhub.entries:curate` | Body `{ "reason": string, "securityCritical": bool }`. Valid only from `approved`. |

**`POST /submissions`**

Request:

```json
{
  "artifactUrl": "https://artifacts.example.internal:443/plugins/acme-snowflake-datasource-2.3.1.zip"
}
```

The request contains no `pluginId`, `version`, `signatureLevel`, or `sha256` fields. All of them are derived on the server. Unknown fields are rejected (`400`), so a client cannot slip in a `signatureLevel` (D-5).

Processing order. The request stops at the first failure:

1. Check `artifactUrl` against the allowed sources. If it fails, return `422 SourceNotAllowed` **before any network I/O** (US1 AS5).
2. Fetch with the safe client (redirects are checked on every hop, internal IPs are blocked, size is capped). Return `422 FetchFailed` or `RedirectNotAllowed`.
3. Extract with limits. Return `422 ArchiveRejected` with reason `PathTraversal`, `SymlinkEscape`, `TooLarge`, or `TooManyFiles`.
4. Verify against the account key set. Return `422 SignatureInvalid` with reason `UnknownKey`, `BadSignature`, `Modified`, `UnsignedFiles`, `MissingRootUrls`, `LevelMismatch`, or `AssetNotAllowed`.
5. Check whether `(pluginId, version)` already exists. Return `409 AlreadyExists` (US1 AS4).
6. Create the entry with `status.phase=submitted` and return `201` with the `CatalogEntry`.

**`GET /catalogentries/{name}/review`** response:

```json
{
  "entry": { "...": "CatalogEntry" },
  "baseline": { "name": "pe-…", "version": "2.3.0" },
  "files":   [{ "path": "module.js", "sha256": "…", "change": "added|removed|modified|unchanged" }],
  "permissions": { "requested": ["…"], "added": ["…"], "removed": ["…"] },
  "hasBackend": true,
  "backendChanged": false,
  "externalAssets": [{ "url": "https://…", "sha256": "…" }]
}
```

When there is no earlier approved version, `baseline` is `null` and the UI shows "First version" (US2 AS1).

### ConfigTemplate: `/configtemplates`

| Method & path | Permission | Behaviour |
|---|---|---|
| `GET`, `LIST` | `pluginhub.entries:read` | `secure` contains only reference names. `status.secureFields=[{name, configured}]`. |
| `POST`, `PUT`, `PATCH` | `pluginhub.entries:submit` | `status.phase` is reset to `pending` on every change (FR-063). Secret values are accepted on write only. |
| `DELETE` | `pluginhub.entries:curate` | |
| `POST /configtemplates/{name}/approve` | `pluginhub.entries:curate` | Self-approval rule: the last editor cannot approve. Sets `CatalogEntry.spec.templateRef` for the matching approved entries. |
| `POST /configtemplates/{name}/reject` | `pluginhub.entries:curate` | |

### SigningKey: `/signingkeys`

| Method & path | Permission | Behaviour |
|---|---|---|
| `GET`, `LIST` | `pluginhub.entries:read` | Returns the public key and state only. |
| `POST /signingkeys` | `pluginhub.signingkeys:write` | Body `{spec:{description}}`. The key pair is generated on the server. Returns `201` **without** any private material. `409` if an active key already exists (use rotate instead). |
| `POST /signingkeys/{name}/rotate` | `pluginhub.signingkeys:write` | The current key becomes `rotated` and a new `active` key is created. Returns the new key. |
| `POST /signingkeys/{name}/retire` | `pluginhub.signingkeys:write` | Allowed only from `rotated`. Sets `needsResigning` on the entries it signed. |
| `POST /signingkeys/{name}/sign` | `pluginhub.signingkeys:sign` | Request `multipart/form-data` with `archive` (zip, size-limited) and `rootUrls[]` (required, exact origins). Response: `application/octet-stream`, the signed `MANIFEST.txt`. Fails if the key is not `active`. Signing does **not** create a catalog entry (R-8a). |
| `PUT`, `PATCH`, `DELETE` | denied | Lifecycle changes go through the routes above. |

### HubSettings: `/hubsettings/default`

| Method | Permission | Behaviour |
|---|---|---|
| `GET` | `pluginhub.entries:read` | |
| `PUT`/`PATCH` | `pluginhub.settings:write` | Validation: `allowedSources[].scheme == "https"`, the host has no wildcard, and the port is in the range 1 to 65535. `internalPluginIds` must not collide with public IDs (`422 InternalIdCollision`, US7 AS3). |

### Public catalog read-through: `GET /publiccatalog`

Permission: `pluginhub.entries:read`. Returns public plugins as read-only `CatalogEntry`-shaped items with `origin=public`. Their artifact URL is always the system-built grafana.com URL. Returns `404` when air-gapped or when `publicCatalogEnabled=false`.

## Stack-scoped (namespaced) resources

Path prefix: `/namespaces/{stack}`.

### Installation: `/installations`

| Method & path | Permission (scope `namespaces:{stack}`) | Behaviour |
|---|---|---|
| `GET`, `LIST`, `WATCH` | `pluginhub.installations:read` | |
| `POST /installations` | `pluginhub.installations:write` | Body `{spec:{pluginId, targetVersion?, pin?, applyTemplate?, replaceExisting?}}`. `422 NotInstallable` if no approved, non-revoked entry matches (FR-041). `409 ExistsOutsideHub` unless `replaceExisting` is set (FR-047). |
| `PATCH /installations/{pluginId}` (set or clear `spec.pin`, or set `spec.targetVersion` for a major upgrade) | `pluginhub.installations:write` | `422 PinNotAllowed` if the pin points at a version that is revoked or not approved (FR-073). |
| `DELETE /installations/{pluginId}` | `pluginhub.installations:write` | Uninstalls the plugin. The data source created from the template is kept, and the response notes that. |

Installs run asynchronously. Clients watch `status.state`. Install failures never put the plugin in a partly-installed state: the previous version stays in service (FR-074).

### StackSettings: `/stacksettings/default`

| Method | Permission | |
|---|---|---|
| `GET` | `pluginhub.installations:read` | |
| `PUT`/`PATCH` `{spec:{autoProvision}}` | `pluginhub.installations:write` | FR-042. |

## Error reasons (machine-readable `Status.details.causes[].reason`)

`SourceNotAllowed`, `RedirectNotAllowed`, `FetchFailed`, `ArchiveRejected`, `SignatureInvalid`, `LevelMismatch`, `AlreadyExists`, `SelfApprovalForbidden`, `InvalidTransition`, `NotInstallable`, `FingerprintMismatch`, `ExistsOutsideHub`, `PinNotAllowed`, `InternalIdCollision`, `KeyNotActive`, `Throttled`.
