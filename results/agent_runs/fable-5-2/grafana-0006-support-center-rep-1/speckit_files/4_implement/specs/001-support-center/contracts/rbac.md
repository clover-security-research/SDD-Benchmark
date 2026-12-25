# Contract: Permissions, roles and access rules

**Feature**: [../spec.md](../spec.md) (FR-001 to FR-009, FR-037, FR-041) | **Research**: [../research.md](../research.md) (R2, R3, R16)

## Actions

| Action | Status | Allows |
|--------|--------|--------|
| `support.bundles:read` | existing | List bundles, read a bundle, its files and its share links; list recipe runs |
| `support.bundles:create` | existing | Create a bundle, list collectors; verify, apply and stop a recipe; read the publisher list |
| `support.bundles:delete` | existing | Delete a bundle |
| `support.bundles:share` | new | Create and revoke share links; reveal the link of a recipe run |
| `support.publishers:write` | new | List, add and remove the current org's trusted publishers |

Actions have no scopes. Holding an action is necessary and never sufficient: the rules under "Access to a bundle" always apply as well.

## Fixed roles

| Role | Status | Actions |
|------|--------|---------|
| `fixed:support.bundles:reader` | existing | `support.bundles:read` |
| `fixed:support.bundles:writer` | existing, extended | `support.bundles:read`, `:create`, `:delete`, and new `:share` |
| `fixed:support.publishers:writer` | new | `support.publishers:write` |

## Grants to basic roles

| Configuration | Grafana Admin | Org Admin | Editor, Viewer |
|---------------|---------------|-----------|----------------|
| Toggle off, `server_admin_only = true` (today's default) | reader, writer (without `:share`) | none | none |
| Toggle off, `server_admin_only = false` | reader, writer (without `:share`) | reader, writer (without `:share`) | none |
| Toggle on, `org_bundles_enabled = true` (default) | all three roles | all three roles, effective in their own org | none |
| Toggle on, `org_bundles_enabled = false`, `server_admin_only = true` | reader, writer | none | none |
| Toggle on, `org_bundles_enabled = false`, `server_admin_only = false` | reader, writer | reader, writer (instance access, as today) | none |

With the toggle off, `support.bundles:share`, `support.publishers:write` and the new role are not declared at all.

## Instance access

```text
canAccessInstance(requester) =
    requester is Grafana Admin
    OR (server_admin_only = false AND requester's role in the current org is Admin)
```

Instance access is required to create or list instance-wide bundles, to use any `/api/support-center/instance/...` route and the legacy list, create and collectors routes, and it gives access to every bundle.

## Access to a bundle

```text
authorizeBundle(requester, bundle) =
    canAccessInstance(requester)
    OR (bundle.scope = org
        AND bundle.orgId = requester's current org
        AND org_bundles_enabled)
```

Applied, after the action check, to: download, read, file list, file content, list share links, create share link, revoke share link, delete, reveal a run's link, and by the recipe runner on behalf of the applying user. A refusal is reported as "not found".

Consequences that tests must assert (SC-006):

- An org Admin of org B, holding every action, gets 404 for every route addressed to a bundle of org A and never sees it in a list.
- An org Admin gets 404 for an instance-wide bundle and 403 on instance-surface routes, with the default configuration.
- A user who is Admin in orgs A and B reaches org A's bundles only while A is their current org.
- A user assigned `fixed:support.bundles:reader` through a custom assignment reaches only bundles of the org where they hold it.
- Switching `org_bundles_enabled` to false removes org access on the next request, without waiting for role changes.

## Recipe runs and publishers

| Object | Org surface | Instance surface |
|--------|-------------|------------------|
| Recipe run | Loaded by (`uid`, current org, scope `org`); others are 404 | Loaded by (`uid`, scope `instance`) |
| Org-added publisher | Loaded and deleted by (`uid`, current org) | Not visible |
| Built-in and configured publishers | Listed read-only | Listed read-only |

## Public access

A share token grants, without any identity: the file list, a listed file's content and the archive of the one bundle the link belongs to, while the link is active and the bundle is shareable. It grants no action, no role and no session. See [http-api.md](./http-api.md).

## Navigation

| Entry | Shown when |
|-------|-----------|
| Administration → General → Support | Toggle on, `org_bundles_enabled`, and the requester holds `support.bundles:read` or `:create` |
| Administration → General → Support (server) | Toggle on and `canAccessInstance` with `support.bundles:read` or `:create` |
| Help → Support bundles | Toggle off (as today) |

Navigation is presentation only; every rule above is enforced by the API.

## Documentation to update

`docs/sources/administration/roles-and-permissions/access-control/custom-role-actions-scopes/index.md` and `.../rbac-fixed-basic-role-definitions/index.md` list the existing actions and roles and need the new ones.
