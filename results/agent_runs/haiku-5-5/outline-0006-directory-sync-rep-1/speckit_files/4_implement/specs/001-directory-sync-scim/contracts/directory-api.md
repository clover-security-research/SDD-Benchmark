# Contract: Directory Sync Admin API and Welcome Link

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data**: [../data-model.md](../data-model.md)

These are the internal endpoints the Outline web client uses. They follow the repository's RPC convention, `POST /api/<resource>.<action>`, with JSON bodies and the standard `{ data }` response wrapper. Validation uses Zod schemas in `server/routes/api/directory/schema.ts`, and responses come from presenters (`server/presenters/directoryConnection.ts`, `server/presenters/directorySyncLog.ts`).

## Permissions

| Actor | Allowed |
|-------|---------|
| Admin | All endpoints below |
| Directory manager (`UserFlag.DirectoryManager`, non-admin) | `directory.info`, `directory.update`, `directory.rotateToken`, `directory.logs.list`, `directory.logs.download` |
| Other members | None. Requests return 403 (FR-047, FR-039) |

Enforcement uses the `directorySync` policy (`server/policies/directorySync.ts`). Turning sync on or off and granting the manager flag are admin-only (FR-036).

Each endpoint is gated by `isDirectorySyncAvailable(team)` (R9). When it is false, the endpoint returns 400 `ValidationError` with a message that the feature is disabled.

## Endpoints

### `POST /api/directory.info`

Returns the connection and overview (FR-041).

Request: `{}`

Response `data`:

```json
{
  "available": true,
  "connection": {
    "id": "uuid",
    "providerName": "Okta",
    "baseUrl": "https://workspace.example.com/api/scim/v2",
    "tokenPrefix": "ol_scim_Ab12",
    "defaultRole": "member",
    "lastRequestAt": "2026-12-24T10:00:00.000Z",
    "createdAt": "2026-12-01T09:00:00.000Z"
  },
  "roleMappings": [{ "id": "uuid", "groupName": "Engineering", "role": "member" }],
  "overview": {
    "peopleProvisioned": 412,
    "groupsProvisioned": 18,
    "lastRequestAt": "2026-12-24T10:00:00.000Z",
    "errorsLast24Hours": 3
  },
  "canManage": true,
  "canAdministrate": false
}
```

When there is no connection, `connection` and `roleMappings` are `null` and `overview` is `null`. `canAdministrate` tells the UI whether to show admin-only controls. The full token is never returned here, only `tokenPrefix`.

### `POST /api/directory.create` (admin)

Turns Directory Sync on (FR-036). Creates the connection and generates the first token.

Request:

```json
{ "providerName": "Okta", "defaultRole": "member" }
```

Response `data`: the connection from `directory.info`, plus `token` (plaintext, returned **once**, FR and acceptance scenario 3 of User Story 4).

Errors: 400 if a connection already exists or the feature is unavailable.

### `POST /api/directory.update` (admin or directory manager)

Edits the default role and the role mapping (FR-017, FR-037). Changing either enqueues the role re-evaluation task, which runs within one minute (FR-018).

Request:

```json
{
  "defaultRole": "viewer",
  "roleMappings": [
    { "groupName": "Platform Admins", "role": "admin" },
    { "groupName": "Contractors", "role": "guest" }
  ]
}
```

- `roleMappings` replaces the whole list; each `groupName` is 1–255 characters and unique in the request.
- `providerName` is editable by admins only.

Response `data`: the connection and mappings from `directory.info`.

### `POST /api/directory.rotateToken` (admin or directory manager)

Generates a new token. The previous token stays valid for one hour (FR-038, acceptance scenario 4 of User Story 4).

Request: `{}`

Response `data`: `{ "token": "ol_scim_...", "tokenPrefix": "ol_scim_Ab12", "previousTokenExpiresAt": "2026-12-24T11:00:00.000Z" }`. The plaintext is returned once.

### `POST /api/directory.delete` (admin)

Turns Directory Sync off (FR-040).

Request: `{}`

Effects, in one transaction:

1. Set `revokedAt` and clear both token hashes, so requests are refused (edge case "Revoked or disabled connection").
2. Clear `directoryConnectionId` and `directoryExternalId` on users and groups, so they become editable in the member list (FR-040).
3. Leave suspension state unchanged, so suspended people stay suspended.

Response `data`: `{ "success": true }`.

### `POST /api/directory.logs.list` (admin or directory manager)

Lists sync log entries (FR-044). Entries older than 30 days are never returned (FR-046).

Request:

```json
{
  "status": "4xx",
  "method": "POST",
  "resourceType": "User",
  "query": "jane.doe@example.com",
  "limit": 50,
  "cursor": null
}
```

- `status`: an exact code (`409`) or a class (`4xx`, `5xx`). Optional.
- `method`: one of `GET`, `POST`, `PUT`, `PATCH`, `DELETE`. Optional.
- `resourceType`: `User`, `Group`, `Discovery`, `Unknown`. Optional.
- `query`: matches the `email` or `externalId` columns, or the request body (case-insensitive). Optional.
- Pagination uses a keyset cursor on `(createdAt, id)`.

Response `data`: `{ "entries": [ ... ], "nextCursor": "..." }`. Each entry has the same fields as the download.

### `POST /api/directory.logs.download` (admin or directory manager)

Downloads the entries that match the same filter as `directory.logs.list` (FR-045). Accepts the same request body, without `cursor` or `limit`.

Response: `Content-Type: application/json` with `Content-Disposition: attachment; filename="directory-sync-log-<date>.json"`. The body is an array of entries in the same structure as the list, with the full request and response bodies.

Entries are streamed through the `ctx.body` stream to avoid buffering the whole log in memory.

### `POST /api/users.setDirectoryManager` (admin)

Grants or removes "Manage directory sync" for a member (FR-036, User Story 4 scenario 2).

Request: `{ "id": "<user uuid>", "enabled": true }`

- The target must be a non-suspended member of the same team. Admins are always managers and cannot be removed by this call.
- Removal takes effect on the next request (User Story 4 scenario 2).

Response `data`: the user presenter with `isDirectoryManager`.

### `POST /api/directory.reassignCredential` (admin)

Reassigns an API key or app authorization still in a 14-day handover window (FR-030, research D5).

Request: `{ "type": "apiKey" | "oauthAuthentication", "id": "uuid", "userId": "uuid" }`

- The target user must be an active member of the same team.
- The credential must belong to a directory-suspended user inside the handover window; otherwise 400.

Response `data`: `{ "success": true }`.

## Web route: welcome link

### `GET /auth/directory/welcome?token=<jwt>`

Signs the person in with the **Get started** link (FR-024, FR-025). Mounted on the auth router with `rateLimiter` (AGENTS.md). Not CSRF-protected because it is a sign-in by link, the same pattern as the existing email sign-in callback.

Verification, in order:

1. Parse the token and require `type: "directory-welcome"`, a UUID `id`, and `expiresAt` not in the past (7 days from issue). Otherwise redirect to `/?notice=directory-link-expired`, which shows the expired message and the normal sign-in methods (FR-026).
2. Load the user and verify the signature with `user.jwtSecret` (the rotation in R5 invalidates earlier links).
3. Refuse suspended users and users whose directory connection is revoked. Redirect to `/?notice=user-suspended`, the same message as any suspended account (edge case).
4. On success, call `signIn` to set the session cookie and redirect to the team's home page (FR-024).

The link is never consumed, so the same link works from another device within 7 days (acceptance scenario 4 of User Story 1).

## Errors

All errors use the standard Outline error body. Messages are user-friendly and do not expose internal data (AGENTS.md error rule). Known error classes:

- `ValidationError`: bad body, feature disabled, connection already exists.
- `AuthorizationError`: caller lacks the permission.
- `NotFoundError`: unknown id in the same team.
