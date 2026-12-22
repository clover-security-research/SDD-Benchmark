# Contract: `pluginhub.grafana.app/v0alpha1` HTTP API

Base path: `/apis/pluginhub.grafana.app/v0alpha1/namespaces/{ns}/…`

`{ns}` must equal the namespace bound to the caller's identity. In remote mode, the account
namespace is derived from the service token's claims. A mismatch returns `403`/`404`, so a
caller can't tell whether another account's namespace exists (FR-042). Every endpoint returns
`404` when the `pluginHub` toggle or the Enterprise license is off.

Field definitions are in [data-model.md](../data-model.md). This file defines operations,
authorization, and error behaviour.

## Account-plane resources

| Resource | Verbs | Required action |
|---|---|---|
| `catalogentries` | `list`, `get`, `watch` | `pluginhub.entries:read`. Non-approved entries are filtered out unless the caller has `curate` or `account:admin`, or is the submitter (FR-040). |
| `catalogentries` | `create` | `pluginhub.entries:submit` |
| `catalogentries` | `update`, `patch` | Always `405` / `Forbidden` (immutable, FR-003). |
| `catalogentries` | `delete` | `pluginhub.entries:curate`, only when `phase=rejected` |
| `catalogentries/{name}/approve` | `POST {}` | `pluginhub.entries:curate`, and the caller is not `status.submittedBy` |
| `catalogentries/{name}/reject` | `POST {reason}` | `pluginhub.entries:curate` |
| `catalogentries/{name}/revoke` | `POST {reason}` | `pluginhub.entries:curate` |
| `catalogentries/{name}/review` | `GET` | `pluginhub.entries:curate` |
| `catalogentries/{name}/installslot` | `POST {stack}` / `DELETE` | Service identity `pluginhub-agent` |
| `configtemplates` | `list`, `get`, `watch` | `pluginhub.entries:read` (secrets shown only as presence) |
| `configtemplates` | `create` | `pluginhub.entries:submit` |
| `configtemplates/{name}/approve\|reject\|revoke` | `POST` | Same as entries, including the self-approval ban |
| `configtemplates/{name}/materialize` | `POST {stack}` | `pluginhub.templates:materialize` (service identities only, remote mode) |
| `signingkeys` | all | `pluginhub.account:admin`. `get`/`list` are also allowed for the `pluginhub-agent` identity, to sync keyring snapshots. |
| `signingkeys/{name}/sign` | `POST {manifest: <plaintext JSON>}` | `pluginhub.entries:submit`; key `origin=generated` and `state=active` |
| `artifactsources` | all | `pluginhub.account:admin` (read is also allowed for `pluginhub-agent`) |
| `hubsettings` | `get` | `pluginhub.entries:read` |
| `hubsettings` | `update` | `pluginhub.account:admin` |
| `publiclistings` | `list`, `get` | `pluginhub.entries:read`. Returns empty when air-gapped. |

## Stack-plane resources (stack namespace)

| Resource | Verbs | Required action |
|---|---|---|
| `installations` | `list`, `get`, `watch` | `plugins:install` or `plugins:write` (Admin page access) |
| `installations` | `create` (install), `delete` (uninstall) | `plugins:install` (FR-027) |
| `installations` | `patch spec.pinnedVersion` (pin/unpin) | `plugins:install` (FR-027, spec decision 8) |
| `installations/{id}/reapplytemplate` | `POST` | `plugins:install` **and** `datasources:write` |
| `stacksettings` | `get` | `plugins:install` or `plugins:write` |
| `stacksettings` | `update` | `plugins:install` (FR-038) |

`status` on `installations` is written only by the agent identity.

## Subresource payloads

### `POST catalogentries` (submit)

Request:

```json
{
  "apiVersion": "pluginhub.grafana.app/v0alpha1",
  "kind": "CatalogEntry",
  "metadata": { "name": "acme-snowflake-datasource--1.4.0" },
  "spec": {
    "pluginId": "acme-snowflake-datasource",
    "version": "1.4.0",
    "downloadUrl": "https://artifacts.acme.example/plugins/acme-snowflake-datasource-1.4.0.zip",
    "configTemplateRef": "acme-snowflake-default"
  }
}
```

The response is `201`, with `status.phase = "submitted"` and the full `status.manifest` filled in.
The request is synchronous. Fetching and verifying are bounded by `[plugin_hub] fetch_timeout`
(default 120s).

### `GET catalogentries/{name}/review`

```json
{
  "entry": { "...": "CatalogEntry" },
  "previousApproved": "acme-snowflake-datasource--1.3.2",
  "warnings": [
    { "code": "BackendExecutable", "message": "Approving allows server-side code to run with the Grafana server's privileges and data source access on every installing stack." },
    { "code": "PublicCatalogUnavailable", "message": "…" }
  ],
  "diff": {
    "files": { "added": ["…"], "removed": ["…"], "changed": ["…"] },
    "permissions": { "added": [{"action":"…","scope":"…"}], "removed": [] },
    "externalAssets": { "added": [], "removed": [], "changed": [] },
    "executables": { "added": [], "removed": [], "changed": [] }
  },
  "template": {
    "name": "acme-snowflake-default",
    "nonSecret": { "url": "…", "jsonData": { "…": "…" } },
    "secureFields": { "privateKey": true, "password": false }
  }
}
```

### `POST installations` (install)

```json
{ "metadata": { "name": "acme-snowflake-datasource" },
  "spec": { "pluginId": "acme-snowflake-datasource", "source": "private", "pinnedVersion": null, "applyTemplate": true } }
```

The response is `201` with `status.state = "pending"`. The agent picks the install up
immediately, so it does not wait for the next 15-minute tick. Clients watch the resource or poll
it until it reaches `active` or `failed`. There is **no** URL, origin, or signature-level field.
The fetch location, level, and origin all come from the server (FR-014, FR-015, FR-023).

## Error reasons

Errors use the Kubernetes `Status` object. The value of `details.causes[].reason` is stable and
the UI maps it to a message.

| HTTP | reason | When |
|---|---|---|
| 403 | `Forbidden` | Missing permission (audited as `denied`) |
| 403 | `SelfApprovalForbidden` | The approver is the submitter (FR-007) |
| 409 | `DuplicateVersion` | The (pluginId, version) pair already exists (FR-004) |
| 409 | `InvalidTransition` | A state transition not allowed by FR-002 |
| 409 | `NotInstallable` | The entry is not `approved`, or the public listing is not found (FR-028) |
| 422 | `SourceNotAllowed` | URL, redirect hop, or asset not on an allowed source. The response includes `allowedSources[]` (US1-3) |
| 422 | `DestinationForbidden` | The resolved IP is internal and the source is not registered with `allowPrivateNetwork` |
| 422 | `InsecureScheme` | Not https |
| 422 | `ArtifactTooLarge` / `ArchiveLimitExceeded` | R6 limits |
| 422 | `UnsafeArchivePath` | Traversal, absolute path, or link escape |
| 422 | `SignatureInvalid` | Manifest signature does not verify |
| 422 | `UnknownOrInactiveKey` | The key ID is not in the keyring, or is retired/removed (at submit, install, or update) |
| 422 | `SignatureLevelMismatch` | The manifest type is not `private` (or is `private-glob`) for a private entry |
| 422 | `ChecksumMismatch` | A file, external asset, or artifact hash differs from what was recorded |
| 422 | `UnsignedFiles` / `MissingFiles` | Extra or missing files |
| 422 | `IdentityMismatch` | The plugin ID or version differs between request, manifest, and `plugin.json` |
| 422 | `RootURLMismatch` | `AppURL` is not covered by `rootUrls` |
| 422 | `PluginIDConflict` | Shadowing (FR-029). `details` says whether it collides with `core`, `public`, or `otherPublisher` |
| 422 | `DependencyUnresolved` | R8 |
| 422 | `SecretInJsonData` | A template's non-secret field looks like a secret |
| 429 | `InstallSlotsExhausted` | Includes a `Retry-After` header |
| 503 | `SourceUnavailable` | Retryable. The running version is left untouched |
