# Contract: Permissions, Settings and Metrics

## Permissions

| Action | Checked in | Allows |
|---|---|---|
| `plugins.catalog:submit` | Global organization | Submit; view own submissions |
| `plugins.catalog:curate` | Global organization | Review, approve, reject, revoke, see rollout |
| `plugins.catalog:admin` (new) | Global organization | Keys, sources, internal designations, account settings, credentials, audit |
| `plugins:install` (existing) | Existing install check | Install, uninstall, pin, unpin, opt in |

No action implies another. Approving also requires a human user who is not the submitter.

## Fixed roles

| Role | Permission | Granted by default to |
|---|---|---|
| `fixed:plugins.catalog:author` | `plugins.catalog:submit` | Grafana Admin |
| `fixed:plugins.catalog:curator` | `plugins.catalog:curate` | Grafana Admin |
| `fixed:plugins.catalog:admin` | `plugins.catalog:admin` | Grafana Admin |
| `fixed:plugins:maintainer` (existing) | `plugins:install` | Grafana Admin, unchanged |

Organization Admin receives none of these. Even a Grafana Admin needs a second person to approve their own submission.

## Settings

```ini
[plugin_hub]
# Hosts that plugin archives and assets may be downloaded from, in addition to
# sources registered in Plugin Hub. Comma-separated, exact host or host:port.
allowed_hosts =
# Plugin IDs treated as internal and eligible for adoption. These plugins must
# still be signed and approved.
internal_plugin_ids =
# Stops Grafana's own requests to grafana.com and other public services.
air_gapped = false
max_archive_size = 512MB
max_unpacked_size = 2GB
max_file_count = 20000
```

Existing `plugin_admin_enabled = false` also disables Hub installs. An invalid host or size stops startup with a clear error.

Feature toggle: `pluginHub`, experimental, off by default, owned by the catalog squad.

## Metrics

| Metric | Type | Labels |
|---|---|---|
| `grafana_plugin_hub_submissions_total` | counter | `origin`, `outcome` |
| `grafana_plugin_hub_decisions_total` | counter | `decision` |
| `grafana_plugin_hub_installs_total` | counter | `trigger`, `outcome` |
| `grafana_plugin_hub_install_duration_seconds` | histogram | `trigger` |
| `grafana_plugin_hub_update_lag_seconds` | histogram | none |
| `grafana_plugin_hub_installations` | gauge | `state`, `pinned` |
| `grafana_plugin_hub_last_successful_sync_timestamp_seconds` | gauge | none |
| `grafana_plugin_hub_verification_failures_total` | counter | `reason` |

All labels come from fixed sets. Plugin IDs, publishers, accounts and addresses are never labels. `trigger` is `manual`, `rollout`, `update` or `converge`. Totals for published entries, approvals, installs and pins are also added to usage statistics, as counts only.
