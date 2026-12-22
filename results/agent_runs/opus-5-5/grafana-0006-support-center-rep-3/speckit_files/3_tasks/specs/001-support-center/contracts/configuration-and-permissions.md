# Contract: Configuration, Feature Toggle and Permissions

**Feature**: `001-support-center` | Decisions: [../research.md](../research.md) R-04, R-17, R-18

## Feature toggle

| Name | Stage (13.4) | Default | Restart | Owner |
|---|---|---|---|---|
| `supportCenter` | experimental (public preview + on by default at 13.5) | off | required | `grafanaOperatorExperienceSquad` |

## `[support_bundles]` settings

| Key | Default | Valid range | Notes |
|---|---|---|---|
| `enabled` | `true` | bool | existing |
| `server_admin_only` | `true` | bool | existing; controls instance-wide access |
| `public_keys` | `""` | age X25519 recipients | existing; disables viewer and share |
| `org_bundles_enabled` | `true` | bool | grants roles to org Admins |
| `share_links_enabled` | `true` | bool | |
| `share_link_ttl` | `168h` | 1h–720h | from link creation; never extended |
| `server_log_lines` | `2000` | 100–100000 | ring buffer size per replica |
| `connectivity_max_endpoints` | `10` | 0–50 | per bundle |
| `connectivity_allowed_cidrs` | `""` | comma-separated CIDRs | re-allows ranges in org context |
| `connectivity_blocked_cidrs` | `""` | comma-separated CIDRs | extra denied ranges |
| `max_active_log_overrides` | `10` | 1–100 | instance-wide |
| `recipe_publisher_keys` | `""` | `<base64 key>:<name>`, comma-separated | instance-level publishers |

Invalid values fall back to the default and log a warning at startup (FR-048). Env overrides follow `GF_SUPPORT_BUNDLES_<KEY>`.

## RBAC

| Action | Meaning |
|---|---|
| `support.bundles:read` | list, view info/files, download (existing) |
| `support.bundles:create` | create bundles, verify/apply/stop recipes (existing) |
| `support.bundles:delete` | delete bundles (existing) |
| `support.bundles:share` | create, list, revoke, reveal share links (new) |
| `support.publishers:write` | list/add/delete org trusted publishers (new) |

| Role | Actions | Grants with toggle on + `org_bundles_enabled` | Grants otherwise |
|---|---|---|---|
| `fixed:support.bundles:reader` | read | `Admin`, `Grafana Admin` | unchanged |
| `fixed:support.bundles:writer` | read, create, delete, **share** | `Admin`, `Grafana Admin` | unchanged |
| `fixed:support.publishers:writer` (new) | `support.publishers:write` | `Admin`, `Grafana Admin` | not registered |

Instance-wide operations additionally require Grafana server admin while `server_admin_only = true`.

## Observability

| Kind | Name | Labels |
|---|---|---|
| Histogram | `grafana_support_bundle_duration_seconds` | `scope` = `org` \| `instance` |
| Counter | `grafana_support_bundle_share_downloads_total` | none |
| Usage stats | `stats.support_bundles.created.{org,instance}.count`, `stats.support_bundles.collector.<uid>.count`, `stats.support_bundles.share_links.count`, `stats.support_bundles.share_downloads.count`, `stats.support_recipes.applied.{builtin,configured,org}.count` | – |
| Audit log (Info, logger `supportbundle.audit`) | `bundleUID`, `orgID`, `user` or `shareLinkUID` + `shareLinkLabel`; never the token | – |
