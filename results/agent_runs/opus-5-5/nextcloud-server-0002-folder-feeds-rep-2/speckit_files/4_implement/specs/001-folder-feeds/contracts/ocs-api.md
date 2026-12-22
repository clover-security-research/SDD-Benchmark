# Contract: Files OCS API – Add from Link and Feeds

**Feature**: `001-folder-feeds` | Data shapes: [../data-model.md](../data-model.md)

Base: `/ocs/v2.php/apps/files/api/v1`. All endpoints are `OCSController` methods declared with `#[ApiRoute]`, require a logged-in user (`#[NoAdminRequired]` unless noted) and the `OCS-APIRequest: true` header, and return the standard OCS envelope (`ocs.meta`, `ocs.data`). They are included in `apps/files/openapi.json` (regenerated with the OpenAPI extractor). Public share sessions are refused (no logged-in user).

Common error mapping:

| HTTP | When |
|---|---|
| 400 | Validation error. `data.error` is a machine code (below); `data.message` is translated. |
| 403 | Feature disabled by admin (`link_import_disabled`, `feeds_disabled`) or folder not eligible (`folder_not_allowed`). |
| 404 | Folder/feed/import not found **or** caller lacks permission (existence is not revealed). |
| 429 | Rate limit exceeded. |

Error codes: `invalid_url`, `unsupported_scheme`, `credentials_in_url`, `unreachable` (message: "This address can't be reached from Nextcloud"), `too_large`, `invalid_name`, `name_taken`, `auth_required`, `interval_too_short`, `invalid_schedule`, `budget_reached`.

Shared types:

```ts
type Auth =
  | { type: 'none' }
  | { type: 'basic', user: string, password: string }
  | { type: 'token', token: string }
  | { type: 'keep' }                       // edit only: keep saved sign-in (FR-015)

type Schedule =
  | { type: 'hourly' }                     // minute of creation is used
  | { type: 'daily', hour: number, minute: number }
  | { type: 'weekly', weekday: 1|2|3|4|5|6|7, hour: number, minute: number }
  | { type: 'triggered' }
```

---

## Check an address

`POST /link/check` – `#[UserRateLimit(limit: 30, period: 60)]`

Request: `{ folderId: number, url: string, auth?: Auth, feedId?: number }` (`feedId` + `auth.type = 'keep'` lets an editor check with the saved sign-in without seeing it).

200:

```json
{ "reachable": true, "suggestedName": "NP-204-rev7.pdf", "size": 1832211, "error": null }
```

`reachable: false` with `error` ∈ `unreachable | auth_rejected | http_error | too_large | unsupported_scheme | credentials_in_url | invalid_url`. Nothing is written; at most a `HEAD`/1-byte ranged `GET` is sent.

## Add from link (one-off)

`POST /link/imports` – `#[UserRateLimit(limit: 20, period: 60)]`

Request: `{ folderId: number, url: string, name?: string, auth?: Auth }`

202: `{ id: number, name: string /* intended name, final may get " (2)" */, size: number|null }`

Pre-conditions (checked before queuing): master switch on, `folderId` creatable by caller (FR-001/FR-028), address passes the guard, announced size ≤ max, budget not already exhausted.

`GET /link/imports/{id}` – only the requesting user.

200: `{ id, status: 'queued'|'running'|'done'|'failed', bytesDone: number, bytesTotal: number|null, fileId: number|null, name: string, error: string|null }`

## Feeds

### Feed resource (response)

```ts
type FeedResponse = {
  id: number
  folderId: number
  name: string
  sourceHost: string              // host[:port]
  sourceUrl: string               // full saved address (members may see it; no user-info ever stored)
  fileId: number | null
  fileName: string
  authType: 'none' | 'basic' | 'token'   // never the values (FR-014)
  hasSigningSecret: boolean
  schedule: Schedule
  timezone: string
  triggerUrl: string | null       // absolute URL, only for triggered feeds
  paused: boolean
  pauseReason: string | null
  failCount: number
  lastRun: { at: number, result: string, size: number | null, error: string | null } | null
  nextRunAt: number | null
  creator: { id: string, displayName: string }
  owner: { id: string, displayName: string }
  createdAt: number
  updatedAt: number
}
```

### Endpoints

| Method & path | Body | Success | Notes |
|---|---|---|---|
| `GET /feeds?folderId={id}` | – | 200 `FeedResponse[]` | Feeds of exactly that folder (not subfolders). Caller needs feed permission (create+update) on the folder, else 404. |
| `POST /feeds` | `{ folderId, url, name?, displayName?, auth?: Auth, schedule: Schedule }` | 201 `FeedResponse` | Queues the first run immediately (FR-009). Refused with `interval_too_short` below the admin minimum (FR-008). |
| `PUT /feeds/{id}` | any subset of `{ url, name, displayName, auth, schedule }` | 200 `FeedResponse` | Edit rules: data-model.md → *Edit rules*. Source change without new sign-in → 400 `auth_required`. |
| `DELETE /feeds/{id}` | – | 200 `{}` | Deletes the feed only; the file stays. |
| `POST /feeds/{id}/run` | – | 202 `{ status: 'queued' }` | At most one pending run; repeated calls while pending also return 202. Paused feeds → 400 `paused`. |
| `POST /feeds/{id}/pause` | – | 200 `FeedResponse` | `pauseReason = manual`. |
| `POST /feeds/{id}/resume` | – | 200 `FeedResponse` | Caller becomes creator; `failCount = 0`; next run recomputed; caller's permissions checked first (FR-028). |
| `POST /feeds/{id}/trigger-token` | – | 200 `FeedResponse` | Regenerates the trigger token (old one → 404 immediately). Only for triggered feeds. |
| `PUT /feeds/{id}/signing-secret` | `{ secret: string \| null }` | 200 `FeedResponse` | Set/replace (min. 16 chars) or remove (`null`). Value never returned. |

All mutating feed endpoints use `#[UserRateLimit(limit: 60, period: 60)]` and emit Activity + audit events (FR-038, FR-039).

## Admin settings

`GET /feeds/settings` and `PUT /feeds/settings` – admin only (no `#[NoAdminRequired]`); `PUT` additionally `#[PasswordConfirmationRequired]`.

```ts
type FeedSettings = {
  linkImportEnabled: boolean
  feedsEnabled: boolean
  internalHosts: string[]
  maxFileSize: number        // bytes, 1 MiB .. 50 GiB
  dailyBudget: number        // bytes, 0 = unlimited
  minInterval: number        // seconds, 3600 .. 604800
}
```

`PUT` accepts a partial object, validates all fields first (400 with `data.field` + `data.error` on the first invalid one, nothing saved), then saves and emits one audit entry per changed key with old and new value.

## Capabilities

`GET /ocs/v1.php/cloud/capabilities` → `capabilities.files.link_import`:

```json
{ "enabled": true, "feeds": true, "max_size": 2147483648, "min_interval": 3600 }
```

Only present for logged-in users; absent from public capabilities.
