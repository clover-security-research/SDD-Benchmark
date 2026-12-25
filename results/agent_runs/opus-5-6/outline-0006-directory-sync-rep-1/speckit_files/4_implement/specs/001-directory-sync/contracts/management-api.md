# Contract: Management API and permissions

**Audience**: Outline's web client. RPC style: `POST /api/<resource>.<verb>` with the usual `{ data, policies }` response.

All endpoints use `auth({ type: AuthenticationType.APP })`: **API keys and connected apps cannot use them**, as they can issue credentials and expose personal data. All mutations run in a transaction and are recorded with the acting person.

## Permissions

| Ability | On | Who |
|---|---|---|
| `manageDirectorySync` | Team | Admin, or an active non-guest member with the permission; feature available |
| `administerDirectorySync` | Team | Admin; feature available |
| `approveDirectoryLink` | Team | Admin of the linked workspace. Does not need an eligible plan |
| `grantDirectorySync` | User | Admin, on an active non-guest, non-admin person |
| `readDirectoryStatus` | User | Admin or directory manager in the same workspace |

M = `manageDirectorySync`, A = `administerDirectorySync`.

## `directorySync`

| Endpoint | Ability | Input | Result |
|---|---|---|---|
| `.info` | M | – | Connection, mappings, open alerts |
| `.enable` | A | `provider` | Turns on. Refused if the workspace follows another directory |
| `.disable` | A | – | Turns off, as in [data-model.md](../data-model.md) |
| `.update` | M | `provider?`, `defaultRole?` | `admin` is refused as default |
| `.generateToken` | M | – | Token, **once**, and base URL. Rotates if one exists |
| `.expirePreviousToken` | M | – | |
| `.confirmToken` | A | `tokenLast4` | Fails if the token changed since the page loaded |
| `.setRoleMapping` | M; A if the old or new role is Admin | `externalGroupId`, `role` or null | |
| `.previewRoleMapping` | M | Same | Number of people changed, and number becoming Admin |
| `.overview` | M | – | People, groups, last request, errors in 24 hours |
| `.dismissAlert` | A | `id` | Only `rotate_token` and `propagation_failed` |

```json
{
  "enabled": true,
  "provider": "okta",
  "providerName": "Okta",
  "baseUrl": "https://app.example.com/scim/v2",
  "defaultRole": "member",
  "token": {
    "last4": "x9Qa",
    "createdAt": "2027-03-15T09:00:00.000Z",
    "createdBy": { "id": "…", "name": "…" },
    "isConfirmed": false,
    "previousExpiresAt": null
  },
  "roleMappings": [{ "externalGroupId": "…", "name": "Outline-Admins", "role": "admin" }],
  "alerts": [{ "id": "…", "kind": "last_admin_demotion", "user": { "id": "…", "name": "…" } }]
}
```

Hashes are never returned. Only `.generateToken` returns the token.

## `directorySyncLogs`

| Endpoint | Input | Result |
|---|---|---|
| `.list` (M) | `status?` (`success`, `error` or a code), `method?`, `resource?`, `query?` (exact email or external id), `cursor?`, `limit?` (max 100) | Entries without bodies, `nextCursor` |
| `.info` (M) | `id` | Full entry |
| `.download` (M) | Same filters, no paging | Streamed JSON array, as an attachment, of `.info` entries |

Only the actor's own connection, and only the last 30 days.

## `directoryLinks`

| Endpoint | Ability | Input | Result |
|---|---|---|---|
| `.list` | A or `approveDirectoryLink` | – | Links in either direction. The other workspace's name appears only once active |
| `.create` | A | – | A code, shown once |
| `.preview` | `approveDirectoryLink` | `code` | Connected workspace name, provider, what the directory can do. 10 per hour |
| `.approve` | `approveDirectoryLink` | `code` | Active link. Needs a shared allowed domain, and no own directory or other link |
| `.end` | Admin on either side | `id` | Effective immediately. Also cancels a pending code |

Unknown, expired and used codes give the same error.

## `directoryHandovers`

| Endpoint | Who | Input | Result |
|---|---|---|---|
| `.list` | Admin: open items in the workspace. Others: items offered to them | – | Name, kind, owner, last used, days left |
| `.assign` | Admin | `id`, `userId` | Offered. The member must be active, not a guest, and allowed to create API keys |
| `.accept` | The chosen member | `id` | Key: the new secret, once. App: instructions to authorize it |
| `.decline` | The chosen member | `id` | Returns to pending |

`.assign` and `.accept` never show the old secret, and the admin never sees the new one.

## Changes to existing endpoints

| Endpoint | Change |
|---|---|
| `users.updateDirectoryPermission` (new) | `grantDirectorySync`; input `id`, `allowed`. Removal works even if the person is now suspended |
| `users.list`, `users.info`, `users.update` | Everyone receives `title`. With `readDirectoryStatus`: `directory: { providerName, isManaged, managesRole, isSuspendedByDirectory, suspendedAt }`. Admins also receive `canManageDirectorySync` |
| `users.update`, `users.updateEmail`, `users.update_role` | 400 "Managed by Okta" if a protected field would change. Language, timezone and preferences still work |
| `users.activate` | 400 if suspended by an enabled directory. See the ownership table in [research.md](../research.md) R5 |
| `users.resendInvite` | Refused for directory-managed people |
| `groups.*` | Directory groups refuse rename, description, delete and member changes while sync is on. `externalGroup.provider` is `directory`, with the IdP's name as `displayName` |
| `groups.list` | `source` accepts `directory` |
| `events.list` | Includes directory events, with `actor: null` and `directory: { id, name: "Directory sync", providerName }` |
| Webhooks | Same events, with `actorId: null` |

## Audit event names

`directoryConnections.enable`, `.disable`, `.update`, `.generate_token`, `.expire_token`, `.confirm_token`; `directoryRoleMappings.create`, `.update`, `.delete`; `directoryLinks.create`, `.approve`, `.end` (in both workspaces); `directoryHandovers.assign`, `.accept`, `.decline`; `directorySyncLogs.download` (with the filters); `users.grant_directory`, `users.revoke_directory`.

All are added to `EventHelper.AUDIT_EVENTS`. None contains a token, code or secret.
