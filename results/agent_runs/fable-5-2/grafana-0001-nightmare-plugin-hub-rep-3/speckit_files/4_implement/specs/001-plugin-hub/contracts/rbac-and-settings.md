# Contract: Permissions, Feature Gate and Settings

## Feature gate

| Item | Value |
|---|---|
| Feature toggle | `pluginHub` (experimental; `pkg/services/featuremgmt/registry.go`, owner `@grafana/grafana-catalog`) |
| License feature | `pluginHub` via `licensing.Licensing.FeatureEnabled` (key to be confirmed with licensing owners) |
| Gate closed | `/api/plugin-hub/*` → 404; reconciler not started; account keys not consulted at load; nav and routes hidden |

## RBAC actions

All evaluated globally (as `plugins:install` is today). None has a scope.

| Action | Allows | New? |
|---|---|---|
| `plugins.catalog:submit` | Submit a plugin version; see own submissions | new |
| `plugins.catalog:curate` | Review view, approve, decline, revoke; see all entries, fleet outcomes and events | new |
| `plugins:install` | Install, uninstall, pin, unpin, change auto-provisioning — on the stack where it is held | existing |
| `plugins.catalog:sign` | Use a managed account key to sign a manifest | new |
| `plugins.catalog.trust:read` | View keys, hosts, internal designations, events | new |
| `plugins.catalog.trust:write` | Manage keys, hosts, internal designations, stack enrolment | new |
| *(signed-in, no action)* | List and view **approved** entries | — |

Additional rule not expressible in RBAC: the identity that submitted an entry cannot approve it.

## Fixed roles

| Role | Actions | Default grant |
|---|---|---|
| `fixed:plugins.catalog:submitter` | `plugins.catalog:submit` | Grafana Admin |
| `fixed:plugins.catalog:curator` | `plugins.catalog:curate` | Grafana Admin |
| `fixed:plugins.catalog:signer` | `plugins.catalog:sign` | none |
| `fixed:plugins.catalog:admin` ("account admin") | `plugins.catalog.trust:read`, `plugins.catalog.trust:write`, `plugins.catalog:sign` | Grafana Admin |
| `fixed:plugins:maintainer` (existing) | `plugins:install` | unchanged |

Roles are declared only when the gate is open. The curator role description, shown wherever roles are assigned,
reads: *"Approve private plugins. Approved plugins, including their backend code, run on every stack that installs
them."* (FR-016).

The curator role contains no trust action, and no trust action is implied by `plugins.catalog:curate` (FR-046).

## Settings (`conf/defaults.ini`)

```ini
[plugin_hub]
# Account this instance belongs to. Bound into account signatures (signedByOrg).
account_id =
account_name =

# Empty: this instance is the account's catalog authority.
# Set: this instance is a member stack of the authority at this URL (https only).
catalog_url =
catalog_token =
sync_interval = 60s

# The account's artifact store. Its host is a permitted source for private entries.
artifact_store_url =
artifact_store_token =

# Additional permitted artifact hosts: exact host[:port], comma separated. No wildcards.
allowed_hosts =
# Of the hosts above, those allowed to resolve to private network ranges.
internal_hosts =

# Plugin IDs labelled first-party internal. Descriptive only; does not affect signature checks.
internal_plugin_ids =

# No outbound calls to grafana.com from Plugin Hub, no Hub usage stats, no Grafana key refresh.
isolated = false

update_check_interval = 10m
max_concurrent_installs = 10

max_artifact_size = 512MiB
max_unpacked_size = 2GiB
max_unpacked_files = 20000
```

Rules:
- `account_id` is required when the gate is open; without it the service logs an error and stays disabled.
- `catalog_token` and `artifact_store_token` are secrets: redacted in the settings API and support bundles, never
  logged, and sent only to the exact host they belong to.
- Hosts from configuration and hosts registered through the API are both permitted; the UI shows which is which and
  only registered hosts can be removed through the API.
- `isolated = true` implies the behaviour of `[plugins] public_key_retrieval_disabled = true`.
- Existing settings are untouched: `allow_loading_unsigned_plugins`, `plugin_admin_enabled`, `preinstall*`,
  `update_strategy` keep their current meaning. When `plugin_admin_enabled = false`, Hub install, uninstall and pin
  are unavailable, matching the existing install API.

## Existing endpoints with changed behaviour (gate open only)

| Endpoint | Change |
|---|---|
| `POST /api/plugins/:pluginId/install` | 409 if the plugin ID has a Hub installation on this stack |
| `POST /api/plugins/:pluginId/uninstall` | 409 for Hub-managed plugins; use `DELETE /api/plugin-hub/installations/:pluginId` so the managed data source is cleaned up |
| `PUT`/`DELETE /api/datasources/...` | unchanged code path; template-created data sources are read-only and already refused |
