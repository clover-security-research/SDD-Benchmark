# Contract: Configuration, toggle, roles and telemetry

## Feature toggle

| Name | 13.4 | 13.5 | 13.6 |
|------|------|------|------|
| `supportCenter` | Experimental, off | Public preview, on by default | Removed (GA) |

Defined in `pkg/services/featuremgmt/registry.go`; generated files updated with
`make gen-feature-toggles`. With the toggle off, support bundles behave as they do today.

## Settings

Added to `[support_bundles]` in `conf/defaults.ini` and `conf/sample.ini`. Existing keys are
unchanged.

| Key | Default | Meaning |
|-----|---------|---------|
| `enabled` | `true` | Existing. Off: nothing in this feature responds |
| `server_admin_only` | `true` | Existing. Decides who is entitled to instance-wide bundles and sees Server admin → Support |
| `public_keys` | `""` | Existing. Bundle encryption keys; encrypted bundles have no viewer |
| `org_bundles_enabled` | `true` | Org admins get Administration → Support and the three roles |
| `org_admin_instance_diagnostics` | `false` | Org bundles include the server log excerpt, and org admins may apply logging steps from built-in or instance publishers |
| `share_links_enabled` | `true` | Off: no link works and none can be created |
| `share_link_lifetime` | `7d` | Lifetime of new links; values above `30d` are capped |
| `share_rate_limit_per_minute` | `60` | Share-page requests per source IP |
| `server_log_lines` | `2000` | Lines kept in memory for the excerpt; `0` disables it |
| `max_extra_endpoints` | `10` | Extra endpoints per bundle |
| `connectivity_max_datasources` | `100` | Data sources checked per bundle |
| `max_concurrent_bundles_per_org` | `2` | Bundles in progress per org |
| `max_bundle_size_mb` | `50` | Stored size of one bundle |
| `endpoint_deny_cidrs` | `""` | Extra denied ranges, space separated |
| `endpoint_allow_hosts` | `""` | If set (with or without `endpoint_allow_cidrs`), a destination must match one |
| `endpoint_allow_cidrs` | `""` | See above |
| `endpoint_deny_private_ranges` | `false` | Deny private, CGNAT and unique-local ranges. `true` on Grafana Cloud |

Always denied for extra endpoints and not configurable: loopback, link-local, unspecified,
multicast and the server's own interface addresses.

Instance-level publishers, one section each:

```ini
[support_bundles.publisher.kestrel]
name = Kestrel L2
public_key = <base64 Ed25519 public key>
```

A section with a malformed key or a name that duplicates another publisher is logged as an error
at startup and skipped.

Changes to these settings need a restart, like the existing keys.

## Roles and actions

| Fixed role | Actions | Granted to (org bundles active) | Granted to (otherwise) |
|------------|---------|---------------------------------|------------------------|
| `fixed:support.bundles:reader` | `support.bundles:read` | Admin, Grafana Admin | As today |
| `fixed:support.bundles:writer` | `read`, `create`, `delete`, **`share`** | Admin, Grafana Admin | As today |
| `fixed:support.publishers:writer` (new) | `support.publishers:write` | Admin, Grafana Admin | Not declared |

"As today" = Grafana Admin, plus Admin when `server_admin_only = false`. The actions are added to
`public/app/types/accessControl.ts` and to the RBAC reference documentation.

## Navigation

| Entry | Path | Shown to |
|-------|------|----------|
| Administration → Support | `/support` | Holders of `support.bundles:read` or `:create`, when org bundles are active |
| Server admin → Support | `/support-bundles` | Instance-entitled users with the same permissions |
| (none) | `/support/share` | Anyone with a link |

With the toggle off, the existing Help → Support bundles entry is unchanged.

## Audit log lines

Logger `supportbundle.audit`, level info, one line per action:

| `action` | Fields |
|----------|--------|
| `bundle.created`, `bundle.downloaded`, `bundle.deleted` | `bundleUID`, `orgID`, `scope`, `userID` |
| `bundle.shared`, `link.revoked` | above + `linkUID`, `linkLabel` |
| `bundle.sharedDownload` | `bundleUID`, `orgID`, `linkUID`, `linkLabel` (no user, no token) |
| `recipe.applied`, `recipe.stopped` | `runUID`, `recipeID`, `orgID`, `userID`, `publisherType` |
| `publisher.added`, `publisher.removed` | `publisherUID`, `orgID`, `userID`, `keyID` |

## Usage statistics

| Key | Meaning |
|-----|---------|
| `stats.bundles.count` | Existing |
| `stats.support_center.bundles.org.count`, `…instance.count` | Bundles created per scope |
| `stats.support_center.collector.<uid>.count` | Times each collector was selected |
| `stats.support_center.share_links.count` | Links created |
| `stats.support_center.share_downloads.count` | Downloads through links |
| `stats.support_center.recipes.builtin.count`, `…instance.count`, `…org.count` | Recipes applied per publisher type |

## Metrics

| Name | Type | Labels |
|------|------|--------|
| `grafana_support_bundle_build_duration_seconds` | Histogram | `scope` (`org`, `instance`) |
| `grafana_support_bundle_share_downloads_total` | Counter | none |

Registered once on the injected registerer, following `contribute/backend/instrumentation.md`.
