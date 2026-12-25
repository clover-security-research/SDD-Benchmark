# Contract: Application API, sign-in, settings and email

## RPC endpoints

`POST /api/<name>`, Zod-validated, with the usual `{ data, policies }` responses. Every `directorySync.*` endpoint requires a signed-in session (`AuthenticationType.APP`).

**Access**: A = admin only; M = admin or directory manager; O = the item's new owner.

| Endpoint | Access | Purpose |
|---|---|---|
| `directorySync.info` | M | Connection, token states (never values), approval state, address |
| `directorySync.enable` / `.disable` | A | Turn on with `provider` / turn off |
| `directorySync.update` | M | `provider`, `defaultRole` (not `admin`); `welcomeSigninEnabled` is A |
| `directorySync.overview` | M | Counts, last request, errors in 24 hours |
| `directorySync.createToken` | M | Returns the value once. `approveAdminChanges: true` is A |
| `directorySync.approveToken` | A | Approve a current or previous token |
| `directorySync.revokePreviousToken` | M | Immediate |
| `directorySync.groups` | M | Directory groups for the mapping picker |
| `directorySync.mappings.list` / `.create` / `.update` / `.delete` | M | A whenever the old or the new role is Admin |
| `directorySync.logs.list` / `.info` | M | Filters: `status` (`success`, `error` or a code), `method`, `resource`, `query` |
| `directorySync.logs.export` | M | Same filters; streamed JSON array; recorded in the audit history |
| `directorySync.problems.list` | M | Unresolved problems |
| `directorySync.problems.resolve` | A | `action: "same_person"` clears the old identifier; `"dismiss"` |
| `directorySync.setManager` | A | `userId`, `enabled`; the target must be an active Member |
| `directorySync.links.list` / `.create` / `.preview` / `.accept` / `.end` | A | `.create` returns a code once. `.preview` returns only the name of the workspace that issued the code. |
| `directorySync.handover.list` / `.reassign` | A | `.reassign`: `id`, `userId` |
| `directorySync.handover.assigned` / `.reveal` | O | Items waiting for me; reveal the new key once |

Invalid, expired and non-matching link codes give the same error. Links and handover work in a linked workspace that has no connection of its own.

### Changed endpoints

- `users.update` accepts `title`. It, `users.updateEmail` and `users.update_role` are refused with "Managed by <IdP>" for governed fields.
- `users.activate` is refused while the directory's hold applies.
- `groups.update` (name), `.delete`, `.add_user`, `.remove_user` and `.update_user` are refused for governed groups. Collection and document access is unaffected.
- `users.list` and `users.info` return `title` for all. They return `directory: { provider, governance }`, `suspendedAt`, the suspension origin and `canManageDirectorySync` only to admins, directory managers, and the person themselves.
- `events.list` with `auditLog` includes directory events, with an actor named "Directory sync".

## Welcome sign-in

| Request | Behavior |
|---|---|
| `GET /welcome#token=…` | App page with **Get started**. Loading it changes nothing. |
| `POST /auth/welcome.status` | `{ state: "ready" \| "used" \| "sso" }`. Unknown or invalid tokens give `sso`. |
| `POST /auth/welcome.redeem` | Form post with CSRF. First valid use signs in and redirects home; otherwise redirects to sign-in. |
| `POST /auth/welcome.resend` | For a `used` link within 7 days: emails a single-use link valid for 10 minutes. Always answers `success: true`. |

Every step rechecks: connection on, setting on, person active, email unchanged, link not revoked, no other sign-in method used. Redeem and resend are rate-limited.

## Settings screens

- **Settings → Authentication** (admins): turn on or off, with the warning to push role groups first and that existing members come under directory control; welcome sign-in; linked workspaces.
- **Settings → Directory sync** (admins and directory managers), with tabs:
  - **Overview**: provider, address, token, approval banner, counts, problems
  - **Roles**: default role and mappings; Admin rows are read-only for directory managers
  - **Sync log**: filters, details shown as plain text, **Download**
  - **Handover** (admins only)
- **Settings → Users** (the spec's "Members"; the existing screen name is kept): "Managed by <IdP>" badge, "Suspended by <IdP>" with the time, and **Allow to manage directory sync**.
- **Settings → Profile**: governed fields are read-only with the badge.
- **Settings → API & Access**: keys and apps handed over to me.

## Emails

| Template | To | When |
|---|---|---|
| `DirectoryWelcomeEmail` | Person | Created or reactivated |
| `DirectoryEmailChangedEmail` | New address | Email changed by the directory |
| `EmailUpdatedEmail` (existing) | Old address | Same |
| `DirectorySigninLinkEmail` | Person | Fresh link requested |
| `DirectoryAdminAlertEmail` | Admins; also directory managers for a last-admin refusal | Admin granted or removed, admin suspended, token made by a manager, last-admin refusal. One per request or role update, listing everyone affected. |
| `DirectoryHandoverEmail` | Admins | Daily while items are outstanding |
| `DirectoryHandoverAssignedEmail` | New owner | Item reassigned |

Each template rechecks its recipient in `beforeSend`.

## Audit events

`directoryConnections.create`, `.update`, `.enable`, `.disable`; `directoryTokens.create`, `.approve`, `.revoke`; `directoryRoleMappings.create`, `.update`, `.delete`; `directoryWorkspaceLinks.create`, `.accept`, `.end`; `directorySyncLogs.export`; `directoryHandoverItems.reassign`, `.complete`; `users.directory_manager_changed`; plus existing `users.*` and `groups.*` events for changes made by the directory.

## Configuration and monitoring

`SCIM_ENABLED` (default `true`, public to the client), documented in `.env.sample`.

| Metric | Type | Tags |
|---|---|---|
| `scim.request` | counter | `status`, `provider` |
| `scim.duration` | distribution, ms | `resource`, `method` |
| `scim.lookup` | counter | `reused` |
| `scim.deprovision_duration` | distribution, ms | `scope` (`connected`, `linked`) |

One `Logger.info("scim", …)` line per request: method, path without query, status, duration, team id.
