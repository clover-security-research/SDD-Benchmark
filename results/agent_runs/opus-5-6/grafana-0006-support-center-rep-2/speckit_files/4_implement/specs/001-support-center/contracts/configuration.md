# Contract: Settings, permissions, metrics and pages

## Settings, `[support_bundles]`

| Setting | Default | Change takes effect |
|---|---|---|
| `enabled`, `server_admin_only`, `public_keys` | unchanged | restart |
| `org_bundles_enabled` | `true` | restart |
| `share_links_enabled` | `true` | restart; existing links then fail |
| `share_link_ttl` | `168h` | restart; new links only |
| `server_log_lines` | `2000` (1–50,000) | restart |
| `connectivity_max_endpoints` | `10` (0–100) | restart |
| `connectivity_allowed_destinations` | empty | restart |
| `connectivity_denied_destinations` | empty | restart |
| `recipe_publisher_keys` | empty | restart |

- Destination entries are separated by spaces or commas: IP, CIDR, `host`, `host:port` or `*.suffix`. A deny entry wins.
- `recipe_publisher_keys`: comma-separated `Display Name:base64key`.
- Invalid values stop startup with a message naming the setting. Ignoring a bad deny entry would be unsafe.
- `conf/defaults.ini` and `conf/sample.ini` are both updated.

Grafana reads these at startup, so "immediately" in FR-044 means as soon as a replica runs with the new value. A feature toggle provider that changes at runtime takes effect on the next request.

## Feature toggle

`supportCenter`: experimental, `false` in 13.4; public preview, `true` in 13.5; removed in 13.6.

## Roles

| Role | Permissions | Granted to when `org_bundles_enabled` is on |
|---|---|---|
| `fixed:support.bundles:reader` | `support.bundles:read` | Admin, Grafana Admin |
| `fixed:support.bundles:writer` | read, create, delete, `support.bundles:share` (new) | Admin, Grafana Admin |
| `fixed:support.publishers:writer` (new) | `support.publishers:write` | Admin, Grafana Admin |

With `org_bundles_enabled` off, grants follow `server_admin_only` as today. With the toggle off, the new role and permissions are not registered.

## Metrics

| Name | Type | Labels |
|---|---|---|
| `grafana_support_bundle_duration_seconds` | histogram | `scope`: `org`, `instance` |
| `grafana_support_share_downloads_total` | counter | none |

## Usage statistics

Existing `stats.bundles.count` stays. New: `stats.support_center.` followed by `bundles_org.count`, `bundles_instance.count`, `collector_<uid>.count`, `shares_created.count`, `share_downloads.count`, `recipes_builtin.count`, `recipes_operator.count`, `recipes_org.count`. Collectors not shipped with Grafana are counted as `other`.

## Audit log lines

Logger `supportbundle.audit`, level info, one line per event across all replicas.

Messages: `Support bundle created`, `… downloaded`, `… shared`, `… deleted`, `Support share link revoked`, `Support recipe applied`, `… stopped`, `Temporary log level started`, `… ended`, `Recipe publisher added`, `… removed`.

Fields as relevant: `orgId`, `uname`, `bundleUid`, `scope`, `shareId`, `label`, `runUid`, `recipeId`, `publisherKeyId`, `publisherSource`, `targetLogger`, `level`. Share-page downloads have `shareId` and no `uname`. Tokens and links are never logged.

## Pages

| Address | Needs |
|---|---|
| `/admin/support` | feature active, `org_bundles_enabled`, and `support.bundles:read` or `create` |
| `/admin/support/recipes` | `support.bundles:create` |
| `/admin/support/publishers` | `support.publishers:write` |
| `/admin/server/support`, `/recipes`, `/log-levels` | instance access |
| `/admin/support/bundles/:uid`, `/admin/server/support/bundles/:uid` | `support.bundles:read` |
| `/support/shared/:token` | none |
| `/support-bundles`, `/support-bundles/create` | redirect to the server page, or the org page without instance access |

Frontend settings gain a `supportCenter` object: `orgBundlesEnabled`, `shareLinksEnabled`, `serverAdminOnly`, `maxEndpoints`, `encryptionEnabled`. Page checks only decide what is shown; the server decides access.
