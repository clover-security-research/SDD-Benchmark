# Contract: Configuration, Permissions and Observability

## Availability

Plugin Hub is available when the `pluginHub` feature toggle is on **and** the license includes the `pluginhub` feature. Both are evaluated on use, not at startup.

## Configuration

New section in `conf/defaults.ini` and `conf/sample.ini`:

```ini
[plugin_hub]
# standalone, hub or member
mode = standalone
# Member only. Must use https.
hub_url =
# Member only. Supports $__file{} and other variable providers.
stack_token =
# Turns off the public catalog, download of Grafana's public keys, and Plugin Hub usage statistics.
air_gapped = false
# Hosts that may serve public plugin archives, in addition to the host of [grafana_com] api_url.
public_source_hosts =
# Optional file with additional armored Grafana public keys, for offline use by Plugin Hub.
grafana_public_keys_file =
max_archive_size_mb = 250
max_unpacked_size_mb = 1024
max_file_count = 10000
max_submissions_per_hour = 20
```

- `member` with a missing token or a `hub_url` that is not `https` logs an error and disables Hub. Grafana still starts.
- `air_gapped` also sets `public_key_retrieval_disabled`, because FR-051 requires key synchronization to be off.
- In `member` mode the connection to the account's own hub remains when `air_gapped` is set.
- `plugin_admin_enabled = false` also disables Hub installs, updates and uninstalls on that stack.
- Hosts, keys and policy are managed through the API, not here, so that they are audited.

## Permissions

| Action | Scope | Fixed role | Default grant |
|---|---|---|---|
| `plugins.catalog:submit` | none | `fixed:plugins.catalog:submitter` | none |
| `plugins.catalog:curate` | none | `fixed:plugins.catalog:curator` | none |
| `plugins.catalog:admin` | none | `fixed:plugins.catalog:admin` | Grafana Admin |
| `plugins:install` | none | existing `fixed:plugins:maintainer` | unchanged |

All are evaluated in the global organization, or in the single organization when `[rbac] single_organization` is set. The curator role's description states that approving a plugin with server-side code allows that code to run on every stack that installs it.

## Audit actions

`entry.submit`, `entry.approve`, `entry.reject`, `entry.revoke`, `template.credentials.replace`, `template.credentials.delete`, `template.credentials.deliver`, `plugin.install`, `plugin.uninstall`, `plugin.update`, `plugin.pin`, `plugin.unpin`, `plugin.stop`, `plugin.verify`, `provisioning.enable`, `provisioning.disable`, `key.add`, `key.retire`, `key.remove`, `source.add`, `source.update`, `source.remove`, `policy.update`, `internal_id.update`, `auto_approve.update`, `stack.enroll`, `stack.token.replace`, `stack.remove`, `rollout.pause`, `rollout.resume`, `rollout.cancel`.

Denied requests use the action that was attempted with outcome `denied`. Field definitions are in [data-model.md](../data-model.md#audit_event).

## Metrics

Follow `contribute/backend/instrumentation.md`: full names, `promauto.With(reg)`, fixed label values. No plugin, host or stack names.

| Metric | Type | Labels |
|---|---|---|
| `grafana_plugin_hub_submissions_total` | counter | `origin`, `result` |
| `grafana_plugin_hub_decisions_total` | counter | `origin`, `decision` |
| `grafana_plugin_hub_installs_total` | counter | `trigger` (user, update, rollout), `result` |
| `grafana_plugin_hub_install_duration_seconds` | histogram | `trigger` |
| `grafana_plugin_hub_verification_failures_total` | counter | `stage`, `reason` |
| `grafana_plugin_hub_fetch_total` | counter | `purpose`, `result` |
| `grafana_plugin_hub_sync_total` | counter | `result` |
| `grafana_plugin_hub_last_successful_sync_timestamp_seconds` | gauge | none |
| `grafana_plugin_hub_update_lag_seconds` | histogram | none |
| `grafana_plugin_hub_installations` | gauge | `origin`, `pinned` |

Usage statistics, prefixed `stats.plugin_hub.`: `entries.published.count`, `approvals.count`, `installs.count`, `pinned.count`, `installations.count`, `update_lag.median_seconds`.
