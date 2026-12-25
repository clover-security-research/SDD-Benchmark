# Contract: Permissions and Roles

Every Plugin Hub route has an explicit evaluator; none is reachable by a merely signed-in user (FR-008). All routes additionally require the Hub gate (toggle + licence) and return `404` when it is off.

## Actions

| Action | Where evaluated | Allows |
|--------|-----------------|--------|
| `plugins.catalog:read` | hub and stack, current org | Read approved entries, descriptive tier |
| `plugins.catalog:submit` | hub, **global org** + recorded account grant | Submit; read own entries (owner tier) |
| `plugins.catalog:curate` | hub, **global org** + recorded account grant | Review, approve, decline, revoke; read all entries (curator tier); rollout status |
| `plugins.catalog.admin:write` | hub, **global org** | Keys, sources, internal ids, stack registration, submit/curate grants, revoke |
| `plugins.catalog.audit:read` | hub and stack, global org | Read the audit trail |
| `plugins:install` (existing) | stack, `ac.UseGlobalOrSingleOrg` | Install, update on demand, major upgrade, pin/unpin, provisioning opt-in/out; installer tier of catalog read |
| `datasources:create` (existing) | stack, current org | Additionally required to apply a template |

## Fixed roles

| Role | Permissions | Default grants |
|------|-------------|----------------|
| `fixed:plugins.catalog:reader` | `plugins.catalog:read` | `Viewer` |
| `fixed:plugins.catalog:submitter` | `plugins.catalog:submit` | **none** |
| `fixed:plugins.catalog:curator` | `plugins.catalog:curate` | **none** |
| `fixed:plugins.catalog:admin` | `plugins.catalog.admin:write`, `plugins.catalog.audit:read` | `Grafana Admin` (hub only) |

The existing `fixed:plugins:maintainer` role is unchanged.

## Rules enforced in the service (not only in route middleware)

1. Submit and curate require **both** the RBAC action in the global org **and** a row in `plugin_hub_grant`; grants are created only through `PUT /api/plugin-hub/grants`, which requires `plugins.catalog.admin:write`. An organization- or stack-scoped assignment alone is insufficient (FR-009).
2. Approve is refused when the actor's user UID equals the entry's submitter (FR-010), regardless of any other role the actor holds, including account admin.
3. Approve, decline and revoke require an interactive user identity; service accounts and API keys are refused.
4. Account admins may revoke without the curate grant (FR-008); they may not approve or decline without it.
5. On a member stack no account-level route is registered at all.
6. The curator role description, the grant endpoint response and the grant UI carry the high-trust statement: "Approving an entry allows its plugin code to run on every stack that installs it." (FR-011)

## Refusals

A request lacking the required permission gets `403` and produces an audit event with `outcome: refused` (US1.2, FR-048). A request naming an entry, key, source or stack of another account gets `404`, identical in body to a non-existent one (FR-014).
