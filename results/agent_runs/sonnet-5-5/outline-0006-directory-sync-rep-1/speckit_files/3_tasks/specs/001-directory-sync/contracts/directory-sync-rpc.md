# Settings RPC contract: `directorySync.*`

Follows Outline's RPC conventions: `POST /api/directorySync.<method>`, JSON body, authenticated user session or API key. Authorization uses the `directoryConnection` policy: **A** = admin only, **M** = admin or directory manager.

| Method | Who | Body | Response |
|---|---|---|---|
| `directorySync.info` | M | none | `{ data: connection, counts: { people, groups, lastRequestAt, errors24h }, connectionAddress }`; 404 when not eligible |
| `directorySync.enable` | A | `{ provider }` | connection |
| `directorySync.disable` | A | none | revokes tokens |
| `directorySync.generateToken` | M | `{ provider? }` | `{ token, connectionAddress }`. The token is returned only here. Rotation keeps the previous token valid for one hour. |
| `directorySync.update` | M | `{ provider?, defaultRole?, roleMapping? }` | connection. 403 if the change grants Admin and the caller is not an admin. Enqueues role re-evaluation. |
| `directorySync.log` | M | `{ status?, method?, resource?, query?, after?, limit?, offset? }` | paginated entries (redacted) |
| `directorySync.logEntry` | M | `{ id }` | one entry with request and response |
| `directorySync.logDownload` | M | same filters as `log` | `application/json` attachment of matching entries, same shape as `log` |
| `directorySync.handoverItems` | A | `{ userId? }` | open items |
| `directorySync.reassign` | A | `{ id, userId }` | item; the key or authorization works again under the new owner |
| `users.updateDirectoryManager` | A | `{ id, directoryManager }` | user. Affects Directory sync settings only. |

Errors use the existing `errors.ts` classes (`AuthorizationError`, `ValidationError`, `NotFoundError`). Changes are written as events and audited with the acting user (FR-038). All routes are rate limited; log and download use a lower limit.

## Existing endpoints changed
- `users.update`, `users.updateRole` and the profile and email routes: return a validation error for directory-managed users' name, email and role.
- `groups.update` and `groups.add_user` / `groups.remove_user`: reject directory-linked groups.
- `users.list` and `users.info` presenters: add `isDirectoryManaged`, `directoryProvider`, `title`, `directoryManager` (visible to admins and, for the badge, to members who can see Members, per A11).
