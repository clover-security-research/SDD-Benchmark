# Contract: Authenticated OCS API

**Feature**: `001-access-requests`

Base: `/ocs/v2.php/apps/files_sharing/api/v1`. Controller: `OCA\Files_Sharing\Controller\AccessRequestAPIController` and `AccessRequestRuleAPIController` (both `OCSController`). All routes require a signed-in user (`#[NoAdminRequired]`), keep the default CSRF / `OCS-APIRequest` handling, and are documented with OpenAPI annotations so `apps/files_sharing/openapi.json` is regenerated.

## Rules that apply to every endpoint

1. **Authorisation comes first.** Each handler resolves the acting user from the session and checks entitlement before reading or changing anything else.
2. **One answer for "not yours".** When the caller is neither the requester of a request nor a current decider of its item, or is not a current decider of a folder, the answer is `404` with the same body as for an id that does not exist. No endpoint distinguishes "exists but forbidden" from "does not exist".
3. **Feature off** (`shareapi_allow_access_requests` not effective): every endpoint answers `404`.
4. **Levels** are the integers 1 (View), 2 (Edit), 3 (Edit & share).
5. **Text fields** are returned raw as JSON strings; clients render them as text, never as HTML.

## Data shapes

`AccessRequestOwn` — what a requester may see about their own request:

```text
id: int, reference: string, fileId: int, state: "pending"|"approved"|"declined"|"withdrawn"|"expired",
requestedLevel: int, grantedLevel: int|null, message: string, declineNote: string|null,
createdAt: int, retryAfter: int|null
```

It never contains item details, the owner, or anything about deciders.

`AccessRequestForDecider` — what a current decider sees:

```text
id: int, reference: string, fileId: int, state: string,
requester: { type: "user"|"email"|"federated", id: string, displayName: string|null,
             remoteDisplayName: string|null, verifiedIdentity: string, hasAvatar: bool },
requestedLevel: int, maxGrantableLevel: int, canApprove: bool, cannotApproveReason: string|null,
message: string, createdAt: int,
decidedBy: { uid: string, displayName: string }|null, decisionChannel: "app"|"email"|"rule"|null, grantedLevel: int|null
```

`requester.id` / `verifiedIdentity` is the uid, the confirmed email address or the full Cloud ID. `displayName` (self-provided) and `remoteDisplayName` are unverified labels. `maxGrantableLevel` is `min(requestedLevel, what the caller may grant)`.

`AccessRequestRule`:

```text
id: int, folderId: int, kind: "group"|"domain", value: string, valueDisplayName: string,
creator: { uid: string, displayName: string }, createdAt: int, active: bool
```

## Requests

### `POST /access-requests`

Create or replace the caller's request. `#[UserRateLimit(limit: 20, period: 3600)]`.

| Param | Type | Notes |
|---|---|---|
| `fileId` | int > 0 | Any number is accepted; the item is not looked up |
| `level` | int 1–3 | |
| `message` | string ≤ 1000, optional | |

- `200` → `AccessRequestOwn` with `state: "pending"`. Identical in shape and timing behaviour for every `fileId` the caller cannot access (work is deferred to a background job).
- `400` invalid parameters.
- `409` the caller already holds the requested level or higher on an item **they can access** (only reachable when the caller has access).
- `429` rate limit, or the caller's previous request for this `fileId` was declined less than 24 hours ago (`retryAfter` set).

### `GET /access-requests/own?fileId={int}`

- `200` → `AccessRequestOwn` for the caller's most recent request for that reference, or `200` with `null` data when there is none. Never looks at the item.

### `DELETE /access-requests/{id}`

Withdraw the caller's own pending request.

- `200` → `AccessRequestOwn` (`state: "withdrawn"`); `404` not the caller's request; `409` no longer pending.

### `GET /access-requests?fileId={int}`

Pending requests for an item, for deciders.

- `200` → `list<AccessRequestForDecider>`; `404` when the caller is not a current decider of that item (including when the item does not exist).

### `POST /access-requests/{id}/approve`

| Param | Type | Notes |
|---|---|---|
| `level` | int 1–3, optional | Defaults to the requested level |

- `200` → `AccessRequestForDecider` (`state: "approved"`, `grantedLevel`).
- `403` `level` is above the requested level or above the caller's `maxGrantableLevel`. Nothing changes.
- `404` caller is not a current decider.
- `409` already answered, withdrawn or expired → body carries `state` and `decidedBy` ("Already answered by …").
- `422` the share could not be created under the instance's sharing rules → body carries the share manager's translated message; the request stays pending.

### `POST /access-requests/{id}/decline`

| Param | Type | Notes |
|---|---|---|
| `note` | string ≤ 500, optional | |

- `200` → `AccessRequestForDecider` (`state: "declined"`); `404` / `409` as above.

### `GET /apps/files_sharing/access-requests/{id}/avatar` (index.php route)

Normalised PNG of a federated requester's avatar.

- `200 image/png` for the requester's own session or a current decider; `404` otherwise or when no avatar is stored. Served with `Content-Security-Policy: default-src 'none'` and `X-Content-Type-Options: nosniff`.

## Auto-approve rules

All three require the caller to be a current decider of the folder; otherwise `404`. When rules are disabled by the admin, `GET` returns `200` with an empty list and `POST` returns `403`.

### `GET /access-request-rules?folderId={int}` → `200 list<AccessRequestRule>`

### `POST /access-request-rules`

`#[UserRateLimit(limit: 30, period: 3600)]`

| Param | Type | Notes |
|---|---|---|
| `folderId` | int | Must be a folder |
| `kind` | `"group"` \| `"domain"` | |
| `value` | string | Group id the caller is a member of, or an exact domain |

- `200` → `AccessRequestRule`; `400` invalid value or not a folder; `403` caller is not a member of the group; `409` rule already exists.

### `DELETE /access-request-rules/{id}` → `200`; `404` unknown rule or caller is not a current decider of its folder.

## Capabilities

`OCA\Files_Sharing\Capabilities` adds, under `files_sharing`:

```text
access_requests: { enabled: bool, email: bool, federated: bool, rules: bool }
```
