# Data Model: Directory Sync

All tables use UUID primary keys and `createdAt`/`updatedAt`, matching existing models. Migrations are generated with `yarn sequelize migration:create`. Indexes on large existing tables use `CREATE INDEX CONCURRENTLY` per repository migration practice.

## DirectoryConnection (`directory_connections`) — one per team

| Field | Type | Notes |
|---|---|---|
| id | UUID | |
| teamId | UUID FK teams | unique, cascade on team delete |
| provider | enum string | `okta`, `entra`, `jumpcloud`, `onelogin`, `other`. Used for "Managed by" labels. |
| enabled | boolean | Off revokes the token (FR-039). |
| tokenHash | string, null | SHA-256 hex. Unique index. |
| tokenPrefix | string, null | First 8 characters, display only. |
| previousTokenHash | string, null | Valid until `previousTokenExpiresAt`. Indexed. |
| previousTokenExpiresAt | date, null | Rotation + 1 hour. |
| defaultRole | enum UserRole | Default `member`. |
| roleMapping | JSONB | Array of `{ group: string, role: UserRole }`. Replaced whole on update. |
| settingsLastSetByAdmin | boolean | False when a non-admin last changed token, default role or mapping (A-2). Caps roles at Member. |
| createdById / updatedById | UUID FK users | Audit. |
| lastRequestAt | date, null | For Overview. |

Validation: `defaultRole` and mapping roles in allowed set. Mapping `group` non-empty, max 255, unique per entry. At most 200 entries.

## DirectorySyncLog (`directory_sync_logs`)

| Field | Type | Notes |
|---|---|---|
| id | UUID | |
| teamId | UUID | Indexed with `createdAt` desc. No FK cascade lock; cleaned by task and on team delete. |
| method | string | |
| path | string | |
| query | string | |
| resource | enum | `Users`, `Groups`, `Discovery`, `Other` |
| status | smallint | Indexed with team and createdAt. |
| durationMs | integer | |
| requestHeaders | JSONB | Redacted. |
| requestBody | JSONB/text | Redacted. |
| responseBody | JSONB/text | Redacted. |
| email | string, null | Lowercased, extracted. |
| externalId | string, null | Extracted. |
| searchText | text | Path, query and redacted body. Trigram GIN index for "anywhere in the request" filter. |
| createdAt | date | Retention: 30 days. |

Body size cap per stored field: 256 KB, with a `truncated: true` marker, so a 1,000-member group request cannot bloat the table. The cap is applied after redaction.

## DirectoryWorkspaceLink (`directory_workspace_links`)

| Field | Type | Notes |
|---|---|---|
| id | UUID | |
| teamId | UUID FK | The confirming workspace. |
| linkedTeamId | UUID FK | The other workspace. |
| confirmedById | UUID FK users | Admin of `teamId`. |
| confirmedAt | date | |

Unique (`teamId`, `linkedTeamId`). A link is effective only when both directed rows exist and a `TeamDomain` is shared. Removing either row, or the shared domain, ends it.

## User (new columns)

| Field | Type | Notes |
|---|---|---|
| externalId | string(255), null | IdP identifier. Partial unique index (`teamId`, `externalId`) where not null. |
| directoryManaged | boolean default false | Name, email and role read-only (FR-017). Cleared when directory sync is turned off. |
| jobTitle | string(255), null | Shown on the profile (FR-011). Presented in `presentUser`. |
| canManageDirectory | boolean default false | "Manage directory sync" (R-17). |
| suspendedByDirectory | boolean default false | Drives "Suspended by <IdP>". |

Existing `suspendedAt` and `suspendedById` stay. `suspendedById` is null for directory suspensions. Case-insensitive email lookup uses the existing email column with `lower()`. If no suitable index exists, add `(teamId, lower(email))`.

State transitions:

```text
none ──create/link──▶ Active (directoryManaged)
Active ──active:false / DELETE──▶ Suspended (suspendedByDirectory)   [blocked if last admin]
Suspended ──active:true (directoryManaged only)──▶ Active + welcome email
```

A manual admin suspension of a directory-managed person is cleared only by an IdP `active: true` (edge case in spec).

## Group (new columns)

| Field | Type | Notes |
|---|---|---|
| externalId | string(255), null | Partial unique index (`teamId`, `externalId`). |
| directoryManaged | boolean default false | Name and membership read-only. Name limited to 255 (truncated, A-8). |

Group display-name uniqueness within a team already exists. A conflict returns SCIM `409 uniqueness`.

## ApiKey and OAuthAuthentication (new columns)

| Field | Type | Notes |
|---|---|---|
| disabledForHandoverAt | date, null | Set on directory suspension. |
| handoverExpiresAt | date, null | `disabledForHandoverAt + 14 days`. Credentials listed for reassignment only while this is in the future. |

Reassign: set the owning `userId` to an active user in the same team and clear both fields.

## Derived and non-persisted

- **Role mapping evaluation**: pure function of (explicit role, group names, mapping, default, cap).
- **Welcome token**: a JWT, not stored.
- **List cache**: Redis `scim:{teamId}:{resource}:v{n}:{hash}`, TTL 10 minutes. Counter `scim:{teamId}:{resource}:ver`.
- **Overview counts**: people provisioned (`directoryManaged` users), groups (`directoryManaged` groups), `lastRequestAt`, errors in the last 24 hours (count of logs with status ≥ 400).

## Relationships

```text
Team 1─1 DirectoryConnection
Team 1─* DirectorySyncLog
Team *─* Team (via DirectoryWorkspaceLink, mutual)
Team 1─* User (externalId, directoryManaged, canManageDirectory)
Team 1─* Group (externalId, directoryManaged) ─* GroupUser ─ User
User 1─* ApiKey / OAuthAuthentication (handover fields)
```

## Post-design constitution re-check

The model keeps secrets as hashes, scopes every table by `teamId`, and leaves content tables untouched, so the gates in plan.md still pass. The residual risk is the cross-workspace link (A-1), which needs product and security sign-off before release.
