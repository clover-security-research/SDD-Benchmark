# Contract: Directory settings API (RPC, under `/api`)

All are `POST`, authenticated with `AuthenticationType.APP` (session), as account-level controls must not be changed through API keys. All return 404 when `SCIM_ENABLED=false`. Authorization is through the `directoryConnection` policy. Each call re-reads the actor, so a withdrawn permission takes effect on the next request.

| Endpoint | Who | Body | Result |
|---|---|---|---|
| `directorySync.info` | admin, directory manager | none | Connection (provider, enabled, token prefix, base URL, default role, mapping, `lastRequestAt`), overview counts and policies. |
| `directorySync.enable` / `directorySync.disable` | admin only | `provider` (enable) | Turning off revokes tokens and clears `directoryManaged` flags (FR-039). |
| `directorySync.generateToken` | admin, directory manager | none | `{ token, baseUrl }` shown once. Previous token is valid for one hour. Rate limited. |
| `directorySync.update` | admin, directory manager | `provider`, `defaultRole`, `roleMapping[]` | Saves and queues role re-evaluation. A manager supplying `admin` anywhere gets `403` (A-2). |
| `directorySync.logs.list` | admin, directory manager | `status` (`2xx`/`4xx`/`5xx`), `method`, `resource`, `q` (email or externalId), pagination | Entries in on-screen shape. |
| `directorySync.logs.info` | same | `id` | Full entry. |
| `directorySync.logs.download` | same | same filters as list | JSON file of exactly the matching entries (see sync-log-format.md). |
| `directorySync.credentials.list` | admin | none | Credentials in their handover window with days remaining. |
| `directorySync.credentials.reassign` | admin | `id`, `type` (`apiKey`/`oauth`), `userId` | Transfers and re-enables. Target must be an active person in the workspace. |
| `directorySync.links.list` / `.confirm` / `.remove` | admin | `teamId` | Mutual workspace link management (A-1). |
| `users.updateDirectoryPermission` | admin only | `id`, `canManageDirectory` | Grants or withdraws "Manage directory sync". |

Existing endpoints changed:

- `users.update`, `users.updateRole`, `groups.update`, `groups.add_user`, `groups.remove_user`: reject changes to directory-managed fields with `ValidationError` ("Managed by <IdP>").
- `users.info` / `users.list` presenters: add `directoryManaged`, `jobTitle`, `suspendedByDirectory` and `directoryProvider`, shown only to admins and directory managers (A-7).

## Auth route

`GET /auth/directory.welcome?token=<jwt>`: verifies the token, creates a session and redirects to home. Generic failure page for an expired or invalidated link or a suspended person. Rate limited.
