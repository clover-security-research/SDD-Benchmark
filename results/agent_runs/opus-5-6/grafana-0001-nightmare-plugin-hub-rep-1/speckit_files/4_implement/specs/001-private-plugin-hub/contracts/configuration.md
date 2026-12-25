# Contract: Configuration, Permissions, Manifest and Telemetry

## Settings

Added to `conf/defaults.ini` and `conf/sample.ini`:

```ini
[plugin_hub]
# standalone, hub or member
mode = standalone
# Directory for Hub-managed plugins. Must not be inside paths.plugins.
path = data/plugin-hub
# Trusted artifact hosts, as host or host:port. No wildcards. Ignored on members.
allowed_hosts =
# Never contact grafana.com for listings, public plugins or keys
air_gapped = false
# Hosts the official public source serves archives from
public_download_hosts =
# Extra CA bundle for artifact hosts
ca_cert_path =

# member only
hub_url =
hub_token =
hub_ca_cert_path =

sync_interval = 60s
max_download_size_mb = 500
max_expanded_size_mb = 2048
max_files = 20000
fetch_timeout = 10m
cache_max_size_mb = 5120
```

Startup fails with a clear message if `path` overlaps `paths.plugins`, `mode` is unknown, `hub_url` is not HTTPS, or a host contains a wildcard, scheme or path. `hub_token` is redacted in the admin settings view.

`plugin_admin_enabled = false` disables Hub installs. With `plugin_admin_external_manage_enabled = true`, the local activator reports `blocked`, because that environment installs plugins by other means.

## Feature toggle and entitlement

Toggle `pluginHub`: experimental, default `false`, owner `grafanaCatalogSquad`. Entitlement: `licensing.FeatureEnabled("plugins.hub")`. Both are required.

## Permissions

| Action | Fixed role | Default grant |
|---|---|---|
| `plugins.catalog:submit` | `fixed:plugins.catalog:submitter` | Grafana Admin |
| `plugins.catalog:curate` | `fixed:plugins.catalog:curator` | Grafana Admin |
| `plugins.catalog:admin` | `fixed:plugins.catalog:admin` | Grafana Admin |
| `plugins:install` | Existing | Unchanged |

No role includes another. In particular, `curate` grants neither `admin` nor `plugins:install`.

## Manifest extension

`MANIFEST.txt` stays an OpenPGP clear-signed V2 manifest. One optional field is added:

```json
{
  "additionalAssets": [
    {
      "path": "assets/map.bin",
      "url": "https://artifacts.example.com/map.bin",
      "sha256": "64 lowercase hexadecimal characters"
    }
  ]
}
```

- Existing Grafana versions ignore unknown manifest fields, and existing signed plugins are unaffected.
- `path` must be relative, stay inside the plugin folder, and not match an entry in `files`.
- `sha256` is required; otherwise the submission is refused.
- Assets are placed in the plugin folder and served from `/public/plugins/<id>/`. The plugin CDN redirect is skipped for Hub plugins.

## Changes to existing behaviour

All apply only to plugin IDs managed by the Hub on this stack:

| Existing feature | Result |
|---|---|
| `POST /api/plugins/:id/install`, `/uninstall` | `409`, directing the user to the Hub |
| Preinstall, auto-update, Prometheus type migration | Skipped with a log message |
| Update check, Advisor, usage statistics | Private IDs are not sent |
| `/api/gnet/*` with a private ID in the path or query | `404` without contacting grafana.com |
| Frontend settings | `privatePlugins` lists installed private IDs, so that the frontend keeps them out of telemetry |

## Metrics

Registered on the injected registerer. No label contains a plugin ID, host, account or stack.

| Name | Type | Labels |
|---|---|---|
| `grafana_plugin_hub_submissions_total` | Counter | `source`, `outcome` |
| `grafana_plugin_hub_decisions_total` | Counter | `decision` |
| `grafana_plugin_hub_installs_total` | Counter | `trigger`, `outcome` |
| `grafana_plugin_hub_verification_failures_total` | Counter | `stage`, `reason` |
| `grafana_plugin_hub_fetch_duration_seconds` | Histogram | `outcome` |
| `grafana_plugin_hub_approval_to_install_seconds` | Histogram | None |
| `grafana_plugin_hub_update_lag_seconds` | Gauge | None; greatest lag on this stack |
| `grafana_plugin_hub_installations` | Gauge | `state`, `pinned` |
| `grafana_plugin_hub_last_sync_timestamp_seconds` | Gauge | None |

Usage statistics receive only totals: published entries, approvals, installs and pinned installs. The Hub adds nothing in air-gapped mode.
