# Contract: Stack-level HTTP API

Registered on every instance with the Hub gate enabled (hub or member). Base path `/api/plugin-hub/stack`. Permissions in [permissions.md](./permissions.md). Data is served from the stack's last synced snapshot.

## Catalog (unified view)

| Method & path | Permission | Behaviour |
|---------------|------------|-----------|
| `GET /catalog` | `plugins.catalog:read` | Approved private entries at the caller's tier (`member`, or `installer` with `plugins:install`), each with `origin: "private"`, `signatureLevel: "account"`, `internal`, and for installers `installable` / `notInstallableReason` (`outOfScope`). Includes `syncedAt` and `stale: true` when the hub is unreachable. |
| `GET /catalog/{pluginId}` | `plugins.catalog:read` | Approved versions of one plugin at the caller's tier |

Public plugins continue to come from the existing endpoints (`/api/plugins`, `/api/gnet/plugins`); the frontend merges both lists and labels public entries with `origin: "public"` and their existing signature level. No Hub route accepts an archive location for a public plugin, and public installs keep using `POST /api/plugins/{pluginId}/install` unchanged (FR-027, US5.2).

## Installations — `plugins:install` (global on multi-org instances)

| Method & path | Behaviour |
|---------------|-----------|
| `GET /installations` | `[{ pluginId, version, pinned, installedVia, state, lastErrorCode, updateAvailable }]` |
| `POST /installations` | Install or explicitly update (including across a major version) |
| `DELETE /installations/{pluginId}` | Uninstall |
| `PUT /installations/{pluginId}/pin` | `{ "version": "1.4.0" }`; refused unless that version is approved and not revoked. Pinning to a version other than the installed one installs it. |
| `DELETE /installations/{pluginId}/pin` | Remove the pin |

### `POST /installations`

```json
{ "entryUid": "…", "confirmReplace": false, "applyTemplate": true }
```

The request carries only the entry reference; the archive location, fingerprint and manifest always come from the snapshot.

Response `200`:

```json
{
  "pluginId": "acme-snowflake-datasource",
  "version": "1.4.0",
  "template": { "applied": false, "skippedReason": "missingDatasourceCreatePermission" }
}
```

Failures (`422` unless noted), all leaving the stack unchanged and audited:

| Reason code | Meaning |
|-------------|---------|
| `notApproved`, `revoked` | Entry is not installable (FR-004) |
| `outOfScope` | Stack URL is not in the entry's signed scope |
| `sourceNotRegistered`, `redirectRefused`, `addressRefused`, `insecureScheme` | Fetch refused (FR-025/026) |
| `fingerprintMismatch` | Archive differs from the approved fingerprint; nothing unpacked |
| `identityMismatch` | Archive `plugin.json` id or version differs from the entry |
| `unsafeArchive`, `tooLarge` | Path or link escaping the plugin directory, or size limits exceeded |
| `unlistedFile`, `fileMismatch`, `assetMismatch`, `assetNotSigned` | Content not covered by, or not matching, the signed manifest |
| `signatureInvalid`, `keyUnknown`, `keyRetired` | Signature verification failed |
| `corePlugin` (`403`) | Would replace a built-in plugin; cannot be confirmed |
| `replaceConfirmationRequired` (`409`) | Same id installed from a different origin and `confirmReplace` is not true |
| `catalogUnavailable` (`503`) | No snapshot fresh enough to install from; existing plugins keep running |
| `fetchFailed` | Remote failure; message contains only the status code class |

## Provisioning preference — `plugins:install`

| Method & path | Behaviour |
|---------------|-----------|
| `GET /provisioning` | `{ autoProvision, applyTemplates, templateOrgId, updatedBy, updatedAt }` |
| `PUT /provisioning` | `{ "autoProvision": bool, "applyTemplates": bool }`. `applyTemplates` must be sent explicitly when enabling `autoProvision`; `applyTemplates: true` requires the caller to hold `datasources:create`. Default is off. |

## Notices and audit

| Method & path | Permission | Behaviour |
|---------------|------------|-----------|
| `GET /notices` | `plugins:install` | Revocations (with reason), failed updates, out-of-scope skips, skipped templates |
| `POST /notices/{uid}/ack` | `plugins:install` | Acknowledge |
| `GET /audit` | `plugins.catalog.audit:read` | Stack-local audit events |

## Changes to existing endpoints

- `POST /api/plugins/{pluginId}/install` and `/uninstall`: return `409` when `pluginId` has a Hub installation record or is a reserved internal id on a Hub-enabled stack. Otherwise unchanged.
- `GET /api/plugins`, `GET /api/plugins/errors`: account-signed plugins report `signatureType: "account"`; Hub refusals appear as plugin errors with the reason codes above so the stack admin can see why a plugin did not load (US3.5).
- When the Hub gate is off none of the above changes are observable (SC-011).
