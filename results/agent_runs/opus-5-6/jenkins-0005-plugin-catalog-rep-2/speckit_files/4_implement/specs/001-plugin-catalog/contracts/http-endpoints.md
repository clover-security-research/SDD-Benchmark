# Contract: HTTP endpoints

All paths are under `/plugin-catalog`. "Steward" means Plugins/Install, which administrators also hold. "Auditor" means Overall/SystemRead.

**Rules for every endpoint**

- Changes use POST only, with the standard crumb. The server checks permission and object ownership before reading other input.
- While the catalog is off, change endpoints return 409. Settings remain available.
- A missing object and one the user can't see both return 404.
- Exceeding a limit for pending requests or previews returns 429.
- Failures of the JSON endpoints `preview` and `testConnection` include a localised `message` for display.
- Every page is readable with Overall/Read, with fields hidden as described below.

## Pages

| Path | Content |
|---|---|
| `/` | Entries, policies, installed and available versions, and plugins outside the catalog |
| `/entries/<pluginId>` | One entry with its history |
| `/requests/` | Requests; full rows only for the requester, Stewards and auditors |
| `/requests/new` | Request form; signed-in users only |
| `/requests/<id>/` | Review page, or plugin, version and status only for other readers |
| `/sites/` | Private and existing sites, without tokens |
| `/queue/` | Queue, history and window runs |

## Entries

| POST | Who | Parameters |
|---|---|---|
| `/entries/create` | Administrator | `pluginId`, `source`, `policy`, `version`, `notes` |
| `/entries/<pluginId>/configure` | Administrator | as above |
| `/entries/<pluginId>/delete` | Administrator | |
| `/entries/<pluginId>/queueInstall` | Steward | `version` (optional) |
| `/entries/<pluginId>/queueUpgrade` | Steward | `version` (optional) |
| `/entries/<pluginId>/rollback` | Steward | `version` (only without a kept version), `now` (boolean) |

A version the policy doesn't allow returns 400. A rollback target with an active warning returns 409 with the advisory link.

## Requests

| POST | Who | Parameters |
|---|---|---|
| `/requests/preview` | Signed in | `url`; returns `{"id": "…"}` |
| `/requests/create` | Signed in | `justification`, `pluginId`, `version`, `pinned`, `source` or `previewId` |
| `/requests/<id>/edit` | Requester, while pending | as for create |
| `/requests/<id>/approve` | Steward, not the requester | `digest` |
| `/requests/<id>/reject` | Steward | `digest`, `comment` (required) |

`approve` returns 409 when `digest` isn't current, and the page then shows the new content. It returns 403 with an explanation for the requester. Approving twice is accepted and changes nothing.

| GET | Who | Response |
|---|---|---|
| `/requests/previewStatus?id=` | The user who started it | Preview state as JSON |
| `/requests/<id>/previewStatus` | Requester, Steward, auditor | Preview state as JSON |
| `/requests/<id>/export` | Steward, auditor | CSV, see [audit-and-export.md](audit-and-export.md) |

### Preview state

```json
{
  "state": "READY",
  "plugin": {"id": "example", "version": "1.2", "requiredCore": "2.504.3", "size": 123456,
             "dependencies": [{"id": "structs", "version": "362.va_b_695ef4fdf9", "optional": false}]},
  "choices": null,
  "progress": 100,
  "sha256": "…",
  "error": null
}
```

On failure, `error` holds `category`, `message` and, where FR-044 allows, `status`, `contentType` and `excerpt`. Categories: `REFUSED`, `TIMEOUT`, `UNREACHABLE`, `TOO_LARGE`, `NOT_RECOGNISED`. `REFUSED` always has the same message and no other field. Clients must insert all values as text.

## Sites

| POST | Who | Parameters |
|---|---|---|
| `/sites/create` | Steward | `name`, `url`, `certificate`, `token`, `tokenParameter` |
| `/sites/<uuid>/configure` | Owner with Plugins/Install, administrator | as above; blank `token` keeps it, `clearToken` removes it |
| `/sites/<uuid>/delete` | Owner with Plugins/Install, administrator | |
| `/sites/<uuid>/move` | Owner with Plugins/Install, administrator | `position` |
| `/sites/<uuid>/confirmChange` | Administrator, or Steward other than the editor | `changeDigest` |
| `/sites/reorder` | Administrator | ordered ids |
| `/sites/convert` | Administrator | `siteId`, `certificate` |
| `/sites/testConnection` | Steward | `url`, `certificate`, `token`, `tokenParameter`, `uuid` (optional) |

`testConnection` uses a saved token only if the user may edit that site and the tested origin equals the saved one. It returns `{"ok": true, "plugins": 42, "signature": "VALID"}` or `{"ok": false, "category": "UNREACHABLE"}`. Categories: `UNREACHABLE`, `NOT_AUTHORISED`, `NOT_METADATA`, `SIGNATURE_INVALID`. When checking is disabled, `signature` is `NOT_CHECKED`.

A refused address reports `UNREACHABLE`, so the test can't be used to probe addresses.

## Queue

| Method and path | Who | Result |
|---|---|---|
| POST `/queue/applyNow` | Administrator | Starts a run; 409 if one is open |
| GET `/queue/api/json` | Overall/Read | See [queue-api.md](queue-api.md) |

## Settings

The window, allowed hosts, limits, *Latest* switch and on/off control are saved through **Manage Jenkins → Security** (`/manage/configureSecurity/configure`, Overall/Administer).
