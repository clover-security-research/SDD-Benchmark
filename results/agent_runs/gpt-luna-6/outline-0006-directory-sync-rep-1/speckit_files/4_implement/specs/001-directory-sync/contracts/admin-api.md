# Directory Sync Management API Contract

The management UI uses Outline's authenticated RPC API under `/api/`. Requests use the existing JSON request envelope and standard `{ "data": ... }` response envelope. All operations are protected by Outline session authentication, workspace membership, feature entitlement/configuration, and CanCan policy checks.

| Operation | Access | Contract |
|---|---|---|
| `directorySync.get` | Workspace admin or directory manager | Returns provider, enabled state, computed SCIM service address, default role, role mappings, provisioned-person/group counts, most recent request time, and error count for the previous 24 hours. Never returns token hashes or raw tokens. |
| `directorySync.update` | Workspace admin or directory manager | Updates provider and role settings. Only workspace admins may change `enabled`. Validates provider and role values before mutation. Schedules role recalculation after commit when a default or mapping changes. |
| `directorySync.rotateToken` | Workspace admin or directory manager | Generates a token, saves only its hash, and returns the raw token once with the service address. Existing token remains valid for one hour. Response is not retrievable after this call. |
| `directorySync.setManager` | Workspace admin | Grants or removes Directory Sync management for one member. Does not change their workspace role. |
| `directorySync.listLogs` | Workspace admin or directory manager | Returns paginated log records filtered by result/status, method, resource, email, and external ID. Enforces a 30-day maximum range. |
| `directorySync.exportLogs` | Workspace admin or directory manager | Downloads JSON records matching the same filters and serialization shape as `listLogs`. Applies a bounded export limit and stable ordering. |
| `directorySync.reassignCredential` | Workspace admin | Reassigns one eligible API key or OAuth app authorization to a member before its handover expiry; marks the handover record complete. |

## Shared rules

- Admin grants and feature disablement are enforced server-side even when invoked by a directory manager.
- Directory managers may manage provider settings, token, mappings, and logs only for their own workspace. They cannot manage unrelated administrative settings.
- A removed directory-manager grant is effective on the next request.
- If the cloud rollout/plan entitlement is absent, or self-hosted configuration disables Directory Sync, all management operations return the standard authorization/feature-disabled error.
- Turning Directory Sync off clears current and previous token hashes in the same transaction, stops SCIM requests, and does not modify users, groups, profile fields, roles, or memberships.
- Validation errors use Outline's standard API error envelope. SCIM operations use the SCIM error schema in [scim-v2.openapi.yaml](scim-v2.openapi.yaml).
