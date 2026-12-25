# Contract: Admin settings

| Key | Type | Range / default |
|---|---|---|
| `feeds_add_from_link_enabled` | bool | default true; off disables links and all feed runs |
| `feeds_enabled` | bool | default true; off disables creating/running feeds, data kept |
| `feeds_internal_hosts` | string[] | exact host or `*.suffix`; entries validated as hostnames; loopback/link-local never allowed even if listed |
| `feeds_max_file_size` | int bytes | 1 MB – 50 GB, default 2 GB |
| `feeds_daily_budget` | int bytes | ≥ 0, default 10 GB, 0 = unlimited |
| `feeds_min_interval` | int seconds | 3600 – 604800, default 3600 |

Writes only through the admin OCS endpoint (validated, audit-logged). Reads exposed to the UI via initial state; user-facing capability exposes only the two booleans.
