# Contract: OCS API for signed-in users

Base: `/ocs/v2.php/apps/files_sharing/api/v1/access-requests`. Standard OCS envelope, JSON. All routes require a signed-in user and the normal CSRF / `OCS-APIRequest` handling. Controllers carry OpenAPI annotations and `apps/files_sharing/openapi.json` is regenerated.

## Rules that apply to every route

- **Authorisation first**: each handler loads the request or rule, then checks that the caller is its requester or a current decider of the item (as stated per route) before reading or changing anything else.
- **Not yours = not found**: when that check fails the response is `404`, identical to an unknown id (FR-044). No route returns `403` for a request or rule the caller may not know about.
- **Switches**: when the master switch is off every route returns `404`. Rule routes return `404` when rules are switched off.
- **Levels** are the strings `view`, `edit`, `edit-share`. Any other value → `400`.
- **Requester text** (`requesterName`, `message`, `note`) is returned as plain strings; clients render them as text.

## Types

```text
AccessRequestState   = "pending" | "approved" | "declined" | "withdrawn" | "expired"
Level                = "view" | "edit" | "edit-share"

OwnRequest {                       # what a requester sees about their own request
  id: int, state: AccessRequestState, requestedLevel: Level,
  message: string|null, createdAt: int, approvedLevel: Level|null, note: string|null
}

PendingRequest {                   # what a decider sees
  id: int, reference: string,
  requesterType: "local" | "email" | "federated",
  requesterId: string,             # user id, email address or full Cloud ID
  requesterName: string,           # account display name, or the name typed by the requester
  nameSource: "account" | "requester",
  pictureUrl: string|null, pictureSource: "account" | "remote" | null,
  requestedLevel: Level,
  grantableLevels: Level[],        # levels this caller may approve at; may be empty
  blockedReason: string|null,      # why grantableLevels is empty, if it is
  message: string|null, createdAt: int
}

Rule { id: int, folderId: int, kind: "group" | "domain", value: string,
       creatorId: string, creatorDisplayName: string, active: bool, createdAt: int }
```

`grantableLevels` contains only levels that are ≤ the requested level and within what the caller could grant by hand (FR-019). The server applies the same limit again on approve.

## Requester routes

### `GET /item/{fileId}` — state of an item for the caller

Returns only:

```text
{ state: "requestable" | "gone" | "unsupported" | "accessible",
  levels: Level[],                 # levels the caller may ask for; empty unless requestable/accessible
  ownRequest: OwnRequest|null }
```

Never returns name, type, owner, path, size, dates or preview. `accessible` (the caller can see the item) lists only levels above the caller's current one. Rate limited per user.

### `POST /` — create a request

Body: `fileId: int`, `level: Level`, `message?: string (≤ 1000)`.

- `200` with `OwnRequest`. If a rule matched, `state` is already `approved`.
- `400` invalid level or message too long; `404` item not requestable for this caller (same response for gone, unsupported and switched off, apart from the state already disclosed by `GET /item`); `409` caller already holds this level; `429` rate limit.
- Replaces the caller's pending request for the item, if any.

### `DELETE /{id}` — withdraw

Caller must be the requester. `200` with `OwnRequest`; `404` otherwise; `409` when no longer pending.

## Decider routes

### `GET /?fileId={fileId}` — pending requests for an item

Caller must be a current decider of the item, else `404`. Returns `PendingRequest[]`.

### `POST /{id}/approve`

Body: `level?: Level` (defaults to the requested level).

Checks, in order: master switch → request exists and caller is a current decider (else `404`) → request is pending (else `409` with `answeredBy` display name and resulting state) → level ≤ requested and within the caller's own permissions (else `403` with reason) → share created or raised through the share manager as the caller (a refusal by sharing rules → `403` with the manager's message; the request stays pending).

`200` with `{ state: "approved", approvedLevel: Level, shareId: string|null }`.

### `POST /{id}/decline`

Body: `note?: string (≤ 1000)`. Same checks up to "pending". `200` with `{ state: "declined" }`.

### `GET /{id}/picture`

Caller must be a current decider. Returns the stored PNG for a federated requester, `404` otherwise. `Content-Type: image/png`, `X-Content-Type-Options: nosniff`.

## Rule routes

### `GET /rules?folderId={folderId}`

Caller must be a current decider of the folder, else `404`. Returns `Rule[]`; `active` is false when the creator no longer qualifies.

### `POST /rules`

Body: `folderId: int`, `kind: "group" | "domain"`, `value: string`.

Caller must be a current decider of the folder (else `404`). `400` when the target is not a folder, the group does not exist or the caller is not a member, or the domain is not a plain host name. `409` duplicate. `200` with `Rule`.

### `DELETE /rules/{id}`

Caller must be a current decider of the rule's folder, else `404`. `200`.

## Notification actions

The decider notification's actions call `POST /{id}/approve` (no body), `POST /{id}/approve` with `level=view`, and `POST /{id}/decline`. They go through the checks above like any other call.
