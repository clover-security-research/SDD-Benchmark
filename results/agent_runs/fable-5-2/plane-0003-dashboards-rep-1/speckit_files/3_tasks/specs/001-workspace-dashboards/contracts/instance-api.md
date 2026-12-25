# Contract: Instance administration

Base: `/api/instances/` (Django app `plane.license`, instance-admin session, as for existing instance endpoints). UI in `apps/admin`.

## Instance configuration keys (category `DASHBOARDS`)

Read and written through the existing instance configuration endpoint (`GET`/`PATCH /api/instances/configurations/`), declared in `apps/api/plane/utils/instance_config_variables/core.py`.

| Key | Default | Effect when off / empty |
|---|---|---|
| `DASHBOARDS_ENABLED_BY_DEFAULT` | `0` | New workspaces start with dashboards off |
| `ENABLE_PUBLIC_DASHBOARDS` | `1` | No dashboard can be made public; every existing public page and embed becomes unavailable within 1 minute |
| `ENABLE_DASHBOARD_EXTERNAL_METRICS` | `1` | External widgets cannot be created, tested or refreshed; scheduled fetches stop; existing widgets show their last value as stale |
| `DASHBOARD_ALLOW_INTERNAL_SOURCES` | `0` | Workspace internal-source lists are ignored. Always treated as `0` when the deployment is not self-managed |
| `DASHBOARD_INTERNAL_SOURCE_RANGES` | empty | Comma-separated CIDR ranges workspaces may list within |

Validation on write for `DASHBOARD_INTERNAL_SOURCE_RANGES`: each entry must parse as a network and must not overlap loopback, link-local, unspecified, multicast or cloud-metadata addresses → `400` naming the offending entry.

## Per-workspace feature switch

| Method & path | Request | Response |
|---|---|---|
| `GET /api/instances/workspaces/{workspace_id}/dashboards/` | | `{is_enabled}` |
| `PATCH /api/instances/workspaces/{workspace_id}/dashboards/` | `{is_enabled: bool}` | `200` |

Turning the switch off makes every dashboard endpoint for that workspace return `404`, pauses its digests (`feature_disabled`), stops its external fetches and makes its public pages and embeds unavailable.

## Exposed to the web app

The existing instance info response (`GET /api/instances/`) gains three booleans under `config`: `is_public_dashboards_enabled`, `is_dashboard_external_metrics_enabled`, `is_dashboard_internal_sources_enabled`. The permitted ranges are **not** included there; only workspace admins see them, through the workspace dashboard settings endpoint.
