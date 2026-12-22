# Contract: Configuration, RBAC and feature toggle

**Feature**: `001-support-center`

## Feature toggle

| Name | Stage (13.4 → 13.5 → 13.6) | Default | Owner | Generated for |
|---|---|---|---|---|
| `supportCenter` | experimental (off) → public preview (`Expression: "true"`) → removed at GA | off in 13.4 | `@grafana/grafana-operator-experience-squad` | LegacyGo, LegacyFrontend |

The backend evaluates it through OpenFeature per request. When it is off, the new routes return 404, share links are invalid, the poller clears all overrides, the scheduler is idle, and the existing `/support-bundles` UI and API behave exactly as before.

## `[support_bundles]` section (`conf/defaults.ini`, `conf/sample.ini`; env `GF_SUPPORT_BUNDLES_*`)

| Key | Type | Default | Meaning | Spec |
|---|---|---|---|---|
| `enabled` | bool | `true` | existing | – |
| `server_admin_only` | bool | `true` | existing. Now governs **instance-wide** bundles only. | FR-003 |
| `public_keys` | string | `""` | existing age encryption recipients | FR-024 |
| `org_bundles_enabled` | bool | `true` | Grants roles to org Admins (in their org) and enables `/admin/support` | FR-043 |
| `share_links_enabled` | bool | `true` | When false, creating links is refused and existing links stop working | FR-028 |
| `share_link_ttl` | duration | `168h` | Hard link lifetime from creation | FR-028 |
| `server_log_lines` | int | `2000` | Ring-buffer capacity per replica (1–100000) | FR-017 |
| `connectivity_max_endpoints` | int | `10` | Max additional endpoints per bundle (1–50) | FR-014 |
| `connectivity_check_concurrency` | int | `10` | Parallel data source health checks | edge case |
| `connectivity_check_timeout` | duration | `40s` | Overall budget for all data source checks | edge case |
| `connectivity_blocked_cidrs` | string (space-separated CIDRs) | `""` | Extra blocked ranges | FR-015 |
| `connectivity_blocked_hosts` | string (space-separated hostnames, `*.` wildcard allowed) | `""` | Extra blocked hosts | FR-015 |
| `connectivity_allowed_cidrs` | string (space-separated CIDRs) | `""` | Allows ranges that are otherwise blocked (for example loopback for a sidecar proxy) | FR-015 |
| `recipe_publisher_keys` | string | `""` | `;`-separated `Display Name=<base64 Ed25519 public key>` entries. Trusted everywhere. | FR-040 |
| `log_override_poll_interval` | duration | `10s` | How often each replica reloads logging overrides (min 1s, max 60s) | FR-036, SC-004 |

Invalid values are logged at startup and fall back to the default. They never prevent startup.

## RBAC

Actions (existing names kept):

| Action | New? | Used by |
|---|---|---|
| `support.bundles:read` | existing | list, view, download, file viewer, recipe runs list |
| `support.bundles:create` | existing | create bundles, collectors, verify/apply/stop recipes (FR-037) |
| `support.bundles:delete` | existing | delete bundles |
| `support.bundles:share` | **new** | create, list and revoke share links |
| `support.bundles.publishers:read` | **new** | list trusted publishers |
| `support.bundles.publishers:write` | **new** | add and remove org publishers |

Fixed roles (group "Support bundles"):

| Role | Permissions | Grants |
|---|---|---|
| `fixed:support.bundles:reader` (existing) | read | see below |
| `fixed:support.bundles:writer` (existing) | read, create, delete, **share** | see below |
| `fixed:support.bundles:publishers:writer` (**new**) | publishers:read, publishers:write | see below |

Grants:
- `org_bundles_enabled=true` (default): `Admin` (per org, so the permission applies only in that org) **and** `Grafana Admin`, for all three roles. Instance-wide bundles stay limited by `server_admin_only` through the separate eligibility check (R-03).
- `org_bundles_enabled=false`: the previous behaviour (`Grafana Admin` only when `server_admin_only=true`, otherwise `Admin` + `Grafana Admin`) applies to reader and writer, and the publishers role goes to `Grafana Admin` only.
- `Editor` and `Viewer`: none (US1-7).

## Logging / audit keys

Logger `supportbundles.audit`, level info, keys: `action`, `bundleUID`, `orgId`, `actor`, `label` (shares only), `recipeId`/`runUID` (recipes). Tokens are never logged (FR-045).

## Metrics and usage stats

| Name | Type | Labels |
|---|---|---|
| `grafana_support_bundle_build_duration_seconds` | histogram | `scope` (`org`\|`instance`) |
| `grafana_support_bundle_share_downloads_total` | counter | – |

Usage stats keys: `stats.support_bundles.created.org.count`, `stats.support_bundles.created.instance.count`, `stats.support_bundles.collector.<uid>.count`, `stats.support_bundles.share_links.count`, `stats.support_bundles.share_downloads.count`, `stats.support_bundles.recipes_applied.builtin.count`, `…instance.count`, `…org.count`. The existing `stats.bundles.count` is kept.
