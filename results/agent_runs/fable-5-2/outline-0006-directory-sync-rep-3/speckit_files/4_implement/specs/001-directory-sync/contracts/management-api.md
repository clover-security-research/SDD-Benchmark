# Contract: Directory sync management API and settings UI

**Consumers**: the Outline web application. **Style**: the repository's RPC convention, `POST /api/<namespace>.<method>` with a JSON body, validated by zod schemas in `schema.ts`, answered through presenters as `{ data, policies?, pagination? }`.

Design background: [research.md](../research.md) R14, R17, R18, R19, R21. Stored fields: [data-model.md](../data-model.md).

## Rules for every route below

- Requires an interactive signed-in session (`AuthenticationType.APP`). API keys and connected apps are refused.
- Requires the feature to be available to the workspace (`isDirectorySyncAvailable`), otherwise refused.
- Sensitive routes carry `rateLimiter` as noted.
- The actor's workspace is the only workspace addressed. Ids of other workspaces are refused by policy as not found.

Abilities (in `server/policies/`):

| Ability on Team | Who |
|-----------------|-----|
| `configureDirectorySync` | Active admins. |
| `manageDirectorySync` | Active admins, and active people with role Member or higher who hold the directory manager permission. Requires Directory sync to be on. |

## Connection

| Route | Ability | Request | Answer and effects |
|-------|---------|---------|--------------------|
| `directorySync.info` | `manageDirectorySync`, or `configureDirectorySync` when sync is off | none | Connection (`idp`, `defaultRole`, `allowAdminRole`, `tokenLast4`, `tokenCreatedAt`, `hasPreviousToken`, `previousTokenExpiresAt`, `scimUrl`, `enabled`), and overview (`usersProvisioned`, `groups`, `lastRequestAt`, `errorsLast24h`, `roleSyncIssues`). Never a token or hash. |
| `directorySync.enable` | `configureDirectorySync` | `{ idp? }` | Creates the connection if missing, sets the workspace preference. Audit event. |
| `directorySync.disable` | `configureDirectorySync` | none | Clears the preference and both tokens in one transaction. People and groups keep their state and become editable. Audit event. Admins notified. |
| `directorySync.update` | `manageDirectorySync` | `{ idp?, defaultRole?, allowAdminRole? }` | `defaultRole` cannot be `admin`. `allowAdminRole` requires `configureDirectorySync`. Role-affecting changes schedule role re-evaluation, complete within one minute. Audit event. |
| `directorySync.rotateToken` | `manageDirectorySync` | none | Generates a token and returns it **once** as `data.token`. The earlier token, if any, stays valid for one hour. Audit event. Admins notified. Rate limited. |
| `directorySync.revokePreviousToken` | `manageDirectorySync` | none | Ends the earlier token at once. Audit event. Admins notified. |

## Role mappings

| Route | Ability | Request | Notes |
|-------|---------|---------|-------|
| `directoryRoleMappings.list` | `manageDirectorySync` | pagination | Each item: `id`, `groupId`, group name, `role`. |
| `directoryRoleMappings.create` | `manageDirectorySync` | `{ groupId, role }` | Group must be directory-owned in this workspace, one rule per group. `role: "admin"` requires `configureDirectorySync`. |
| `directoryRoleMappings.update` | `manageDirectorySync` | `{ id, role }` | Changing to or from `admin` requires `configureDirectorySync`. |
| `directoryRoleMappings.delete` | `manageDirectorySync` | `{ id }` | Removing an `admin` rule requires `configureDirectorySync`. |

Every change is audited with the person who made it and schedules role re-evaluation.

## Directory managers

| Route | Ability | Request | Notes |
|-------|---------|---------|-------|
| `directorySync.addManager` | `configureDirectorySync` | `{ userId }` | Target must be active with role Member or Admin in the workspace. Audit event `users.grant_directory_manager`. |
| `directorySync.removeManager` | `configureDirectorySync` | `{ userId }` | Audit event `users.revoke_directory_manager`. |

The permission also ends automatically when the person is suspended or their role drops below Member.

## Sync log

| Route | Ability | Request | Answer |
|-------|---------|---------|--------|
| `directorySyncLogs.list` | `manageDirectorySync` | `{ statusClass?: "2xx"\|"4xx"\|"5xx", method?, resourceType?: "User"\|"Group", subject?, limit, offset }` | Newest first. Each item: `id`, `createdAt`, `method`, `path`, `query`, `status`, `durationMs`, `resourceType`, `flags`. Independent filters are combined with AND. |
| `directorySyncLogs.info` | `manageDirectorySync` | `{ id }` | The item plus `requestHeaders`, `requestBody`, `responseBody`, all already redacted. |
| `directorySyncLogs.export` | `manageDirectorySync` | same filters as `list` | JSON file download, an array of items in the `info` shape, at most 10,000 entries, newest first. Rate limited. |

`subject` matches an email address or IdP identifier that appeared anywhere in the request, ignoring case. Entries older than 30 days do not exist.

## Changes to existing routes

| Route | Change |
|-------|--------|
| `users.list`, `users.info` | For admins and directory managers, each person also carries `isDirectoryManaged`, `suspendedByDirectory`, `suspendedAt`, `title`, `isDirectoryManager`. Not exposed to other members. |
| `users.update` (name), `users.updateEmail`, `users.update_role` | Refused for a directory-managed person while sync is on. |
| `users.suspend` | Unchanged for admins. Records `suspensionSource: "admin"`. |
| `users.activate` | Refused while sync is on for a person the directory suspended. Clears `suspensionSource`. |
| `groups.info`, `groups.list` | Each group also carries `isDirectoryManaged`. |
| `groups.update` (name, description), `groups.delete`, `groups.add_user`, `groups.remove_user`, `groups.update_user` | Refused for a directory-owned group while sync is on. |
| `teams.update` | Refuses the Directory sync preference. It changes only through `directorySync.enable` and `directorySync.disable`. |
| `auth.info` (team presenter) | Exposes whether the feature is available and on, and policies `configureDirectorySync` and `manageDirectorySync`. |

## Settings UI contract

| Place | Behavior |
|-------|----------|
| Settings → Authentication | A **Directory sync** switch for admins, shown only when the feature is available. |
| Settings → Directory sync | Listed for admins and directory managers when sync is on. Tabs: **Overview**, **Setup**, **Roles**, **Log**. |
| Setup | IdP picker, the provisioning address with **Copy**, **Generate token**. The token is shown once in a dialog with **Copy**. After a rotation the screen shows when the earlier token expires and a **Revoke now** action. |
| Roles | Default role picker (no Admin option), mapping list. The Admin option and the "Allow the directory to grant the Admin role" switch are disabled for non-admins with an explanation. |
| Log | Filters for status, method, resource type and email or identifier, a detail view, **Download**. |
| Members list | Badge "Managed by {IdP}" and read-only name, email and role for managed people. "Suspended by {IdP}" with the time. Row action **Allow managing directory sync** with a confirmation that states the permission controls who has accounts and what roles they hold. |
| Groups | Directory-owned groups show "Managed by {IdP}". Rename and member controls are disabled with that explanation. |

UI strings follow `AGENTS.md`: US English, full grammar, extracted automatically.
