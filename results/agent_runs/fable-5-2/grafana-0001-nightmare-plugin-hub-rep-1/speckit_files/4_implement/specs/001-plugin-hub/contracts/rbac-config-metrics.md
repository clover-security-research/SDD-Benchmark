# Contract: Permissions, Configuration, Metrics

## Feature toggle and license

| Item | Value |
|------|-------|
| Feature toggle | `pluginHub` (experimental, default off, generated for Go and frontend) |
| License feature | `plugin.hub` via `licensing.Licensing.FeatureEnabled` |

Both are required. With either missing: all `/api/plugin-hub` routes return `404`, account keys
are not resolved, the reconciler does not run, and no UI is shown.

## RBAC

New actions (unscoped, assigned globally, like `plugins:install`):

| Action | Meaning |
|--------|---------|
| `plugins.catalog:submit` | Submit builds; see own submissions |
| `plugins.catalog:curate` | Review, approve, decline, revoke |

New fixed roles:

| Role | Permissions | Default grant |
|------|-------------|---------------|
| `fixed:plugins.catalog:publisher` — "Private plugin publisher" | `plugins.catalog:submit` | Grafana Admin |
| `fixed:plugins.catalog:curator` — "Private plugin curator (high trust)" | `plugins.catalog:curate` | Grafana Admin |

The curator role description reads: *"Approve private plugins for the whole account. Approved
plugins can include server-side code that runs on every stack that installs them. Grant
sparingly."* Neither role is granted to Viewer, Editor or organization Admin.

Existing action reused: `plugins:install` for install, uninstall, pin, unpin and the
auto-provisioning switch on the stack receiving the request.

Not an RBAC action: account administration requires Grafana server admin on the authority.

Rules enforced in the service layer in addition to the action check:

- the submitter of an entry cannot approve it;
- a submitter without curate/install sees detail only for their own entries.

## Configuration (`conf/defaults.ini`)

```ini
[plugin_hub]
# Operator switch in addition to the pluginHub feature toggle and license.
enabled = true
# Empty: this instance is the catalog authority for the account.
# Set: https URL of the authority; this instance is a member stack.
catalog_url =
# Stack credential issued by the authority when the stack was registered.
catalog_token =
# Identity of this stack. Defaults to [environment] stack_id, then "default".
stack_id =
# Comma-separated exact hosts (optionally host:port) private archives and assets may be fetched from.
# No wildcards. Hosts registered by an account admin in the UI are added to this list.
allowed_hosts =
# Refuse submissions whose plugin ID exists in the public catalog. Requires reaching grafana.com;
# set to false for air-gapped deployments.
public_catalog_check = true
reconcile_interval = 5m
max_concurrent_installs = 5
max_archive_bytes = 268435456
max_unpacked_bytes = 1073741824
max_archive_files = 20000
# Organization that receives template data sources created by automatic provisioning.
auto_provision_org_id = 1
```

`catalog_token` is treated as a secret setting (redacted in settings views and logs).
`allow_loading_unsigned_plugins` and every other `[plugins]` setting keep their current meaning.

## Metrics

Prometheus, registered once through the injected registerer. Label values are fixed enumerations.

| Metric | Type | Labels | Covers |
|--------|------|--------|--------|
| `grafana_plugin_hub_entries_submitted_total` | counter | `outcome` (`accepted`, `refused`) | entries published |
| `grafana_plugin_hub_entry_decisions_total` | counter | `decision` (`approved`, `declined`, `revoked`) | approvals |
| `grafana_plugin_hub_installs_total` | counter | `source` (`manual`, `auto_provision`, `update`, `adoption`), `outcome` (`success`, `failed`, `refused`) | installs |
| `grafana_plugin_hub_install_duration_seconds` | histogram | `source` | SC-005 |
| `grafana_plugin_hub_approval_to_install_seconds` | histogram | — | SC-002 |
| `grafana_plugin_hub_update_lag_seconds` | histogram | — | update lag, SC-004 |
| `grafana_plugin_hub_installations` | gauge | `pinned` (`true`, `false`) | pin coverage |
| `grafana_plugin_hub_fetch_refused_total` | counter | `reason` (`host`, `scheme`, `credentials`, `redirect`, `address`) | SC-008 |
| `grafana_plugin_hub_verification_failures_total` | counter | `reason` (`hash`, `unlisted_file`, `path`, `limits`, `identifier`, `signature`, `not_approved`) | SC-006 |
| `grafana_plugin_hub_reconcile_duration_seconds` | histogram | `outcome` | — |

No plugin IDs, versions, user identifiers, hosts or secret values in labels. Nothing is sent to
usage-stats or any external service by Plugin Hub (FR-053).

## Frontend

| Item | Value |
|------|-------|
| Routes | `/plugins/hub/submissions`, `/plugins/hub/review`, `/plugins/hub/review/:uid`, `/plugins/hub/stack`, `/plugins/hub/settings` |
| `AccessControlAction` additions | `PluginsCatalogSubmit`, `PluginsCatalogCurate` |
| Catalog integration | private entries merged into the existing `/plugins` Browse list with an origin badge |
