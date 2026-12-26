# Contract: Settings API and UI

RPC routes under `/api`, following existing conventions: `POST`, zod schemas, `{ data, policies }`, standard errors. **Every route here uses `auth({ type: AuthenticationType.APP })`**, so API keys and connected apps are refused.

## Policies

Abilities on `Team` unless stated.

| Ability                                     | Admin | Directory manager | Extra condition                            |
| ------------------------------------------- | :---: | :---------------: | ------------------------------------------ |
| `enableDirectorySync`                       |   ✓   |                   | Available                                  |
| `disableDirectorySync`                      |   ✓   |                   | Connection exists                          |
| `manageDirectorySync`                       |   ✓   |         ✓         | Available and on                           |
| `manageDirectoryAdmins`                     |   ✓   |                   | Available and on                           |
| `readDirectoryLog`                          |   ✓   |         ✓         | Manager: on; admin: also after turning off |
| `manageDirectoryLinks`                      |   ✓   |                   |                                            |
| `manageHandover`                            |   ✓   |                   |                                            |
| `User`: `updateDirectoryManager`            |   ✓   |                   | Target is an active Member; not self       |
| `User`: `updateProfileFields`, `updateRole` |       |                   | False for managed people, except FR-031    |

A directory manager is a Member, not suspended, with `isDirectoryManager`. Conditions on the connection are checked in the route after it is loaded, as policies are synchronous.

## Connection

| Route                               | Ability                                             | Input → result                                             |
| ----------------------------------- | --------------------------------------------------- | ---------------------------------------------------------- |
| `directorySync.info`                | `manageDirectorySync` or `readDirectoryLog`         | Connection, base URL, token metadata (never a hash)        |
| `directorySync.enable`              | `enableDirectorySync`                               | `provider?`                                                |
| `directorySync.disable`             | `disableDirectorySync`                              |                                                            |
| `directorySync.update`              | `manageDirectorySync`                               | `provider?`, `defaultRole?` (not admin)                    |
| `directorySync.updateAdminControl`  | `manageDirectoryAdmins`                             | `managesAdmins`; turning on clears both tokens             |
| `directorySync.generateToken`       | `manageDirectorySync`; admin if admin control is on | Token, returned once                                       |
| `directorySync.revokePreviousToken` | Same as `generateToken`                             |                                                            |
| `directorySync.overview`            | `manageDirectorySync`                               | People, groups, last request, errors in 24 hours, warnings |

Warnings: email not configured, no token, token should be replaced, last admin kept, failed changes in linked workspaces.

## Role mappings

`directoryRoleMappings.list`, `.create` (`externalGroupId`, `role`), `.update` (`id`, `role`), `.delete` (`id`). Ability `manageDirectorySync`; if the old or new role is Admin, also `manageDirectoryAdmins`. Mapping to Admin while admin control is off is allowed for admins and has no effect; the page says so. Saving schedules the re-evaluation.

## Log

| Route                        | Notes                                                                                                                                        |
| ---------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| `directorySyncLogs.list`     | `status?` (`success`, `error` or a code), `method?`, `resource?`, `query?` (whole email or external ID), pagination; newest first; no bodies |
| `directorySyncLogs.info`     | Full redacted entry                                                                                                                          |
| `directorySyncLogs.download` | Same filters; streams a JSON array of `info`-shaped entries up to the request time, using keyset batches; stops if the client disconnects    |

## Links

| Route                    | Who                     | Notes                                                         |
| ------------------------ | ----------------------- | ------------------------------------------------------------- |
| `directoryLinks.list`    | Admin of either side    | Direction, names, status, failures                            |
| `directoryLinks.create`  | Connected admin         | Returns the code once                                         |
| `directoryLinks.preview` | Other workspace's admin | `code` → connected workspace name and URL, and what it can do |
| `directoryLinks.approve` | Other workspace's admin | `code`, `includeAdminEmails`                                  |
| `directoryLinks.delete`  | Admin of either side    | Also cancels a pending request                                |

`preview` and `approve` are limited to 10 per hour, and give one "invalid or expired code" error for every failure, including a code from the same workspace.

## Handover

`directoryHandover.list` (outstanding items) and `directoryHandover.reassign` (`id`, `userId`). The new owner must be active, in the same workspace, and for an API key able to create one. Reassign destroys the old credential if it still exists, closes the item, and emails the new owner a link to create a key or authorize the app. The key's scopes are shown but limited by what the new owner may do.

## Welcome links

No session needed. All failures return one "link is no longer valid" error.

| Route                             | Input → result                                                           |
| --------------------------------- | ------------------------------------------------------------------------ |
| `POST /api/welcomeLinks.info`     | `token` → account name, email, workspace name, `requiresCode`. Read-only |
| `POST /api/welcomeLinks.sendCode` | `token` → emails a 6-digit code, valid 10 minutes. 5 per hour per link   |
| `POST /auth/welcome`              | Form: `token`, `code?`, CSRF field → session and redirect to home        |

`/auth/welcome` takes no `GET`. It locks the person's row and the link, checks validity, claims first use or consumes the code, then calls `signIn(ctx, "welcome", …)`. At most 10 code attempts per 10 minutes.

## Changed routes

| Route                                                                   | Change                                                                                                                                            |
| ----------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| `users.update`, `users.updateEmail` (POST, GET)                         | Refuse name or email changes for managed people, naming the IdP                                                                                   |
| `users.update_role`                                                     | Managed: refused, except granting or removing Admin while admin control is off. Removal applies the directory's role, whatever role was requested |
| `users.suspend`, `users.activate`                                       | Clear `suspendedByConnectionId`                                                                                                                   |
| `users.updateDirectoryManager` (new)                                    | `id`, `enabled`                                                                                                                                   |
| `groups.update`, `.delete`, `.add_user`, `.remove_user`, `.update_user` | Treat a directory group as external only while its connection is on; also refuse `externalId`                                                     |
| `groups.list`                                                           | `source: "directory"`                                                                                                                             |
| `events.list`                                                           | Include events with no actor and `authType: "scim"`, with actor name "Directory sync"                                                             |

User responses gain `jobTitle` for everyone. For admins, directory managers and the person: `directory: { provider, isManaged, isProfileManaged }`. For admins: `suspendedByDirectory`, `suspendedAt`, `isDirectoryManager`; the person also sees their own `isDirectoryManager`.

## Audit events

New: `directorySync.enable`, `.disable`, `.update`, `.generate_token`, `.revoke_token`, `.download_log`; `directoryRoleMappings.create`, `.update`, `.delete`; `directoryLinks.create`, `.approve`, `.delete` (recorded in both workspaces once both are known); `directoryHandover.reassign`; `users.update` with changes for manager grants. Existing `groups.add_user` and `groups.remove_user` are added to the audit list. None contains a token, code or log content. `DeliverWebhookTask` ignores the new `directory*` events.

## UI

- **Settings → Authentication**: turn Directory Sync on or off (with confirmation); links to and from other workspaces.
- **Settings → Directory sync**, with tabs **Overview**, **Connection**, **Roles**, **Workspaces** (cloud admins only) and **Log**. Turning on admin control warns that existing managed admins without a mapping will lose Admin.
- **Settings → Users** ("Members" in the spec): "Managed by <IdP>" and "Suspended by <IdP>" badges; Allow or stop managing directory sync.
- **Settings → Profile**: read-only name and email with the reason; job title. Job title also appears in the user hover card.
- **Settings → Integration handover**: admins, shown while items are outstanding; opened from the daily email.
- **/welcome**: account, workspace, **Continue**, and a code field for repeat use. The token is removed from the address bar on load.
