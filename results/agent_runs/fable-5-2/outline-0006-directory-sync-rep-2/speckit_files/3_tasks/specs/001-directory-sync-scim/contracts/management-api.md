# Contract: Directory Sync management API, sign-in link and UI

The interfaces Outline's own client uses. They follow the existing RPC conventions: `POST /api/<namespace>.<method>`, JSON body validated by zod schemas, `{ data, policies, pagination }` responses, standard error envelope.

## Common rules

- **Authentication**: session only (`AuthenticationType.APP`). API keys and OAuth access tokens are refused on every route in this document (research R18).
- **Workspace**: always the actor's own workspace. No route accepts a workspace identifier (US5-6).
- **Availability**: when the instance switch is off or the workspace's plan does not include the feature, every route answers as not found / not authorized and the client shows no entry points (FR-053).
- **Abilities** (policies on `Team`):

| Ability | Granted to |
|---------|-----------|
| `toggleDirectorySync` | Admins |
| `manageDirectorySync` | Admins; directory managers who are active and not guests — only while the feature is on |
| `grantDirectoryManager` | Admins |
| `reassignHandover` | Admins |

## Routes

### Turning the feature on and off (FR-045, FR-051)

| Route | Ability | Body | Result |
|-------|---------|------|--------|
| `directorySync.enable` | `toggleDirectorySync` | — | Sets the workspace preference, creates the connection if missing. Returns the connection. Audit: `directoryConnections.enable`. |
| `directorySync.disable` | `toggleDirectorySync` | — | Clears the preference and both token hashes in one transaction, waiting for in-flight provisioning writes. Accounts and groups keep their state and become editable. Audit: `directoryConnections.disable`. |

### Connection (FR-047, FR-048, FR-052)

| Route | Ability | Body | Result |
|-------|---------|------|--------|
| `directorySync.info` | `manageDirectorySync` | — | Connection (below) plus overview counts. |
| `directorySync.update` | `manageDirectorySync` | `idp?`, `defaultRole?` | Updated connection. A `defaultRole` change schedules re-evaluation after commit. Audit: `directoryConnections.update`. |
| `directorySync.rotateToken` | `manageDirectorySync` | `expirePreviousImmediately?: boolean` (default false) | Connection plus `token` — the only time the plaintext is ever returned (FR-049, FR-050). Rate limited. Audit: `directoryConnections.rotate_token` (no token material). |

Connection presentation:

```json
{
  "id": "…",
  "idp": "okta",
  "idpName": "Okta",
  "baseUrl": "https://app.example.com/scim/v2",
  "defaultRole": "member",
  "tokenLast4": "x9Qz",
  "tokenCreatedAt": "…",
  "previousTokenExpiresAt": "…",
  "lastRequestAt": "…",
  "overview": { "users": 412, "groups": 9, "errorsLast24h": 3 }
}
```

Token hashes are never presented.

### Roles (FR-021)

| Route | Ability | Body | Result |
|-------|---------|------|--------|
| `directorySync.mappings.list` | `manageDirectorySync` | pagination | Mappings with the group's id and display name. |
| `directorySync.mappings.create` | `manageDirectorySync` | `groupId`, `role` | Group must be a directory group of this workspace. Schedules re-evaluation. Audit. |
| `directorySync.mappings.update` | `manageDirectorySync` | `id`, `role` | Schedules re-evaluation. Audit. |
| `directorySync.mappings.delete` | `manageDirectorySync` | `id` | Schedules re-evaluation. Audit. |

Re-evaluation of every directory-managed person completes within one minute of the change.

### Sync log (FR-041, FR-042)

| Route | Ability | Body | Result |
|-------|---------|------|--------|
| `directorySync.logs.list` | `manageDirectorySync` | `status?: "2xx"\|"4xx"\|"5xx"`, `method?`, `resourceType?: "user"\|"group"\|"discovery"`, `query?` (email or external identifier, exact, case-insensitive), pagination | Entries newest first, without bodies. |
| `directorySync.logs.info` | `manageDirectorySync` | `id` | One entry with redacted request headers, request body and response body. |
| `directorySync.logs.export` | `manageDirectorySync` | same filters as `list` | `application/json` attachment containing exactly the matching entries in the `logs.info` shape; at most 10,000, with a `truncated` flag. Rate limited. |

Entry presentation:

```json
{
  "id": "…",
  "createdAt": "…",
  "method": "PATCH",
  "path": "/Users/0b9a…",
  "query": null,
  "resourceType": "user",
  "status": 409,
  "durationMs": 41,
  "requestHeaders": { "authorization": "[REDACTED]", "user-agent": "Okta SCIM Client 1.0.0" },
  "requestBody": { "…": "…" },
  "responseBody": { "…": "…" }
}
```

Entries older than 30 days are never returned.

### Directory manager permission (FR-046)

| Route | Ability | Body | Result |
|-------|---------|------|--------|
| `users.grantDirectoryManager` | `grantDirectoryManager` | `id` | Target must be an active, non-guest member of the workspace. Returns the user. Audit: `users.grant_directory_manager`. |
| `users.revokeDirectoryManager` | `grantDirectoryManager` | `id` | Returns the user. Audit: `users.revoke_directory_manager`. |

### Handover (FR-037, FR-038)

| Route | Ability | Body | Result |
|-------|---------|------|--------|
| `directorySync.handover.list` | `reassignHandover` | pagination | Items: `{ type: "apiKey" \| "oauthAuthentication", id, name, last4?, scope, owner, deactivatedAt, reassignableUntil }`. |
| `directorySync.handover.reassign` | `reassignHandover` | `type`, `id`, `userId` | Target must be active, in the same workspace and, for API keys, allowed to hold one. Refused once 14 days have passed. Audit: `api_keys.reassign` / `oauthAuthentications.reassign` with previous and new owner. |

## Changes to existing routes

| Route | Change |
|-------|--------|
| `users.update` | Changing `name` of a directory-managed person is refused while the feature is on, for admins and for the person (FR-018). Other fields unaffected. |
| `users.updateEmail` (request and confirm) | Refused for a directory-managed person while the feature is on. |
| `users.update_role` | Refused for a directory-managed person while the feature is on (FR-023). |
| `users.activate` | Refused for a person suspended by the directory while the feature is on. |
| `users.list`, `users.info` | Add `title` for everyone; add `isDirectoryManaged`, `suspendedByDirectoryAt`, `isDirectoryManager` for admins and directory managers. |
| `groups.update`, `groups.delete`, `groups.add_user`, `groups.remove_user` | Refused for directory groups while the feature is on (FR-025). |
| `teams.update` | Does not accept the `directorySync` preference. |
| `events.list` with `auditLog: true` | Includes directory events; `actor` is null and `authType` is `directory` (FR-054). |
| `auth.info` / team policies | Expose the four abilities above to the client. |
| SSO sign-in (`userProvisioner`) | Does not overwrite name or email of a directory-managed person. |

## Get started link (FR-030 – FR-032)

`GET|POST /auth/directory.callback?token=…`

| Condition | Outcome |
|-----------|---------|
| Valid: correct type and signature, ≤ 7 days old, issued for the account's current email, account active and directory-managed, feature on | Session cookies set for that account only; redirect to home. Reusable. |
| Anything else | Redirect to the normal sign-in page with a notice; no session. |

The route is rate limited, does not depend on which sign-in methods the workspace allows, and records `users.signin` with service `directory`.

## Emails

| Template | Recipient | When |
|----------|-----------|------|
| `DirectoryWelcomeEmail` (`welcome`) | The person | Account created or reactivated by the directory |
| `DirectoryWelcomeEmail` (`emailChanged`), heading "Your Outline sign-in email changed" | The new address only | Email changed by the directory |
| `DirectoryHandoverEmail` | Each active admin | Daily while handover items exist |

## UI contract

| Location | Who | Content |
|----------|-----|---------|
| **Settings → Authentication** | Admins | "Directory sync" switch with confirmation when turning off. |
| **Settings → Directory sync** | Admins, directory managers (only while on) | Tabs: **Overview** (people provisioned, groups, last request, errors in 24 h); **Setup** (IdP preset, base URL with **Copy**, **Generate token** with one-time display, **Copy**, and "End the previous token now" option, per-IdP help text); **Roles** (default role, group → role mapping); **Log** (filters, entry detail, **Download**); **Handover** (admins only; **Reassign** dialog with the warning that holders of the existing secret keep access). |
| **Settings → Members** | Admins, directory managers | "Managed by <IdP>" badge; name, email and role controls read-only for managed people; "Suspended by <IdP>" with time; **⋯ → Allow managing directory sync** / remove (admins only). |
| **Settings → Groups** | Everyone who can see groups | Directory groups shown as externally managed; rename, delete and member controls unavailable. |
| Profile | Everyone who can see the person | Title. |

UI strings use US English, full sentences, and are not added to translation files by hand.
