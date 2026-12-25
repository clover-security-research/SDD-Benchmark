# Contract: Directory settings RPC endpoints (`/api/directory.*`)

Outline RPC convention: `POST /api/<resource>.<action>`, JSON body, `AuthenticationType.APP` only (API keys cannot manage directory credentials), CSRF protected, authorized via policies. "Manager" = admin or directory manager (`can(user, "manageDirectory", team)`); "Admin" = admin only. All return 404 when the feature is disabled by the operator.

| Endpoint | Who | Body | Response |
|---|---|---|---|
| `directory.info` | Manager | — | `{ data: DirectoryConnection, policies }` (never contains token; `tokenLast4`, stats: provisioned people, groups, lastRequestAt, errors24h) |
| `directory.enable` | Admin | `{ idp }` | connection (creates if missing, `enabled: true`) |
| `directory.disable` | Admin | — | connection (`enabled: false`; token rejected immediately) |
| `directory.update` | Manager | `{ idp?, defaultRole?, roleMapping? }` | connection. `defaultRole: "admin"` or any mapping entry with `role: "admin"` → 403 unless actor is Admin. Triggers role re-evaluation task |
| `directory.generateToken` | Manager | — | `{ data: { token, baseUrl, connection } }` — **only response ever containing the token**; previous token stays valid exactly 1 h |
| `directory.logs` | Manager | `{ status?: "2xx"|"3xx"|"4xx"|"5xx"|number, method?, resource?, query?, startedAfter?, startedBefore?, offset, limit }` | paginated `DirectorySyncLog[]` (30-day window); `query` matches emails/externalIds anywhere in the request |
| `directory.logs.info` | Manager | `{ id }` | one entry |
| `directory.logs.download` | Manager | same filters as `directory.logs` | `application/json` attachment with exactly the filtered entries (max 10,000) |
| `users.updateDirectoryManager` | Admin | `{ id, isDirectoryManager }` | user; immediate effect |

Presenter additions: `User` gains `title`, `isDirectoryManager`, `directoryManaged`, `directoryIdp`, `suspendedByDirectory`; `Group` gains `directoryManaged`. Policies: `update`/role edit on directory-managed users and `update`/membership edits on directory groups are denied.

Sync log entry shape (same on screen and in download):

```json
{ "id": "uuid", "createdAt": "ISO", "method": "PATCH", "path": "/scim/v2/Users/…", "resource": "Users", "query": "", "status": 200, "durationMs": 42,
  "requestHeaders": { "authorization": "[REDACTED]" }, "requestBody": "…", "requestBodyTruncated": false,
  "responseBody": "…", "responseBodyTruncated": false }
```
