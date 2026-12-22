# Contract: Workspace and Instance Settings

## Workspace settings: `/api/workspaces/<slug>/dashboard-settings/`

These are served by `plane.app` and shown in the web app under **Workspace settings → Dashboards**.

### `GET`

Any active workspace member can call this. Non-admins receive only the first block of fields below.

```json
{
  "is_enabled": true,
  "allow_public_dashboards": true,
  "public_dashboards_available": true,
  "external_metrics_available": true,
  "internal_sources_available": false,

  "internal_sources": [{"kind": "cidr", "value": "10.20.0.0/16"}, {"kind": "host", "value": "prometheus.internal"}],
  "digest_sender_name": "Brightwater PMO"
}
```

The `*_available` fields are the effective values: the instance setting combined with the workspace setting. The UI uses them to hide controls. `internal_sources` and `digest_sender_name` are returned to workspace admins only.

### `PATCH`

Workspace ADMIN only. Body (all fields optional):

```json
{ "allow_public_dashboards": false, "internal_sources": [ … ], "digest_sender_name": "…" }
```

**Errors**

- `400 internal_sources_not_allowed` when `internal_sources` is sent while the instance `ALLOW_INTERNAL_DASHBOARD_SOURCES` is `0`.
- `400 invalid_internal_source` for any of these, with `detail: {index, reason}`:
  - a CIDR that overlaps loopback, link-local, unspecified, multicast or broadcast
  - a CIDR wider than /8 (IPv4) or /32 (IPv6)
  - an invalid hostname
  - more than 50 entries

**Side effects**

- Writes a `DashboardActivity` row with verb `internal_sources_changed`.
- Changing `allow_public_dashboards` to `false` deletes every `wsdash:share:*` key in the workspace. Public pages and embeds then go unavailable on their next load (FR-038).

`is_enabled` is **not** writable here.

---

## Instance admin: per-workspace feature flag

This extends the existing `plane.license` instance workspace API (`apps/api/plane/license/api/views/workspace.py`). Only instance admins can call it.

| Method & path | Body | Response |
|---|---|---|
| `GET /api/instances/workspaces/` | — | the existing list, with `dashboards_enabled` added per workspace |
| `PATCH /api/instances/workspaces/<workspace_id>/dashboards/` | `{"enabled": bool}` | `200 {"enabled": bool}` |

Turning a workspace's flag off deletes the workspace's share cache keys. Dashboards, public pages, embeds and digests then become unavailable, and all data is kept.

---

## Instance configuration keys

These are edited in the admin app (**Dashboards** page) through the existing instance configuration endpoint (`/api/instances/configurations/`).

| Key | Type | Default | Effect when changed |
|---|---|---|---|
| `ENABLE_DASHBOARDS_BY_DEFAULT` | "0"/"1" | "1" | Default for workspaces that have no settings row yet |
| `ENABLE_PUBLIC_DASHBOARDS` | "0"/"1" | "1" | When "0": public pages and embeds return `unavailable` within 60 s, and enabling public access is refused |
| `ENABLE_EXTERNAL_METRIC_WIDGETS` | "0"/"1" | "1" | When "0": no fetches; widgets show "disabled by administrator"; new external widgets are refused |
| `ALLOW_INTERNAL_DASHBOARD_SOURCES` | "0"/"1" | "0" | When "1": workspace admins can edit `internal_sources`, and it is applied at fetch time. When "0": the lists are kept but ignored |

Each key can also be set through an environment variable of the same name. Defaults are defined in `apps/api/plane/utils/instance_config_variables/core.py`.
