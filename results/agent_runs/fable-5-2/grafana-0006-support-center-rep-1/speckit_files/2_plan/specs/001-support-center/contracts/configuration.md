# Contract: Configuration, feature toggle and observability

**Feature**: [../spec.md](../spec.md) (FR-008, FR-019, FR-019a, FR-020, FR-028, FR-038, FR-042 to FR-046) | **Research**: [../research.md](../research.md) (R9, R11, R18, R19)

## Feature toggle

| Name | Stage | Default | Restart |
|------|-------|---------|---------|
| `supportCenter` | Public preview (Grafana 13.5), general availability planned for 13.6 | off | required |

Defined in `pkg/services/featuremgmt/registry.go`; generated files updated with `make gen-feature-toggles`. With the toggle off nothing in this document except the three existing settings has any effect.

## Settings: `[support_bundles]`

Existing keys keep their meaning.

| Key | Default | Meaning |
|-----|---------|---------|
| `enabled` | `true` | Existing. Turns support bundles, and with them all of Support Center, on or off |
| `server_admin_only` | `true` | Existing. When true only Grafana Admins may use the server admin Support page and create or access instance-wide bundles |
| `public_keys` | empty | Existing. When set, bundles are encrypted; the viewer and share links are then unavailable |
| `org_bundles_enabled` | `true` | New. Org admins can use Support Center for their own org. When false they have no Support Center access |
| `share_links_enabled` | `true` | New. When false no link can be created and existing links are refused |
| `share_link_lifetime` | `7d` | New. Lifetime of a link from its creation. Values above `30d` are treated as `30d`, values below `1h` as `1h` |
| `share_rate_limit_per_minute` | `30` | New. Requests to share addresses allowed per client address per minute |
| `max_additional_endpoints` | `10` | New. Endpoints per bundle, including those from a recipe. `0` disables additional endpoints |
| `endpoint_deny_list` | empty | New. Space-separated CIDR ranges, host names or `*.suffix` patterns that additional endpoints must never reach, in addition to the built-in denials |
| `endpoint_allow_list` | empty | New. Same syntax. When set, additional endpoints may reach only these; built-in denials still apply |
| `log_excerpt_lines` | `2000` | New. Lines kept in memory per replica for the server log excerpt. `0` disables the excerpt |
| `org_full_log_excerpt` | `false` | New. When true, org-scoped bundles contain the unfiltered excerpt. Intended for single-tenant instances |
| `recipes_enabled` | `true` | New. When false no recipe is verified or applied, and pending steps are skipped |
| `org_log_level_steps_enabled` | `true` | New. When false, recipes with a `log_level` step are refused on org pages |
| `max_concurrent_builds` | `3` | New. Bundles building at once on the instance |
| `max_concurrent_builds_per_org` | `1` | New. Bundles building at once per org |

Built-in endpoint denials, not configurable: loopback, link-local (including cloud metadata addresses), unspecified, multicast and broadcast addresses, `fd00:ec2::254`, `100.100.100.200`, and IPv4-mapped, 6to4 and NAT64 forms of any of them. Only http and https, including after a redirect.

`[security] data_source_proxy_whitelist`: when non-empty, additional endpoints must also match it.

Invalid values (unparseable CIDR, negative number) stop the service from starting with a message naming the key, rather than falling back to a wider default.

## Settings: `[support_bundles.publisher.<id>]`

One section per instance-level trusted publisher. `<id>` is 1 to 32 characters of `[a-z0-9-]`.

| Key | Meaning |
|-----|---------|
| `display_name` | Shown as **Verified · \<display_name\>**. 1 to 64 characters |
| `public_key` | Standard base64 of a 32-byte Ed25519 public key |

A section with an invalid key or a display name equal to a built-in publisher's stops startup with a message naming the section.

Both blocks are added to `conf/defaults.ini` and, commented, to `conf/sample.ini`, and documented in the configuration reference.

## Frontend settings

`config.supportCenter` in the boot data, present only when the toggle is on:

```json
{
  "orgBundlesEnabled": true,
  "shareLinksEnabled": true,
  "shareLinkLifetimeSeconds": 604800,
  "maxAdditionalEndpoints": 10,
  "recipesEnabled": true,
  "bundlesEncrypted": false
}
```

It carries no deny or allow list, no publisher key and no limit that an attacker could use; it only lets the UI hide what the server would refuse.

## Log lines (FR-044)

Logger `supportbundle.audit`, level info, one line per event. Message is the event name; data is in keys.

| Message | Keys |
|---------|------|
| `Support bundle created` | `bundleUid`, `scope`, `orgId`, `userId`, `recipeRunUid` |
| `Support bundle downloaded` | `bundleUid`, `scope`, `orgId`, `userId` |
| `Support bundle deleted` | `bundleUid`, `scope`, `orgId`, `userId` |
| `Support bundle share link created` | `bundleUid`, `orgId`, `userId`, `linkUid`, `linkLabel` |
| `Support bundle share link revoked` | `bundleUid`, `orgId`, `userId`, `linkUid`, `linkLabel` |
| `Support bundle share link download` | `bundleUid`, `orgId`, `linkUid`, `linkLabel` |
| `Support recipe applied` | `runUid`, `recipeId`, `scope`, `orgId`, `userId`, `publisherOrigin`, `publisherKeyId` |
| `Support recipe stopped` | `runUid`, `scope`, `orgId`, `userId` |
| `Support publisher added` | `orgId`, `userId`, `publisherKeyId` |
| `Support publisher removed` | `orgId`, `userId`, `publisherKeyId` |

Never logged: share tokens, token hashes, share URLs, endpoint URLs before redaction, recipe payloads, public keys in full. `linkLabel` is user text: it is passed as a value so that the log encoder escapes it, and it is never part of the message.

Refused share requests are counted, not logged per request, so that guessing cannot fill the log.

## Metrics (FR-045)

Registered with `promauto.With(reg)` on the registerer given to the service, following `contribute/backend/instrumentation.md`.

| Name | Type | Labels | Meaning |
|------|------|--------|---------|
| `grafana_support_bundle_build_duration_seconds` | histogram | `scope` (`org`, `instance`) | Time from request to a terminal state |
| `grafana_support_bundle_share_downloads_total` | counter | none | Archives downloaded through share links |

No label carries an org, user, address, label or UID.

## Usage statistics (FR-045)

Reported through the existing usage statistics function of the service.

| Key | Meaning |
|-----|---------|
| `stats.bundles.count` | Existing, unchanged |
| `stats.support_bundles.org.count`, `stats.support_bundles.instance.count` | Bundles created per scope |
| `stats.support_bundles.collector.<uid>.count` | Times each collector was selected |
| `stats.support_bundles.share_links.count` | Links created |
| `stats.support_bundles.share_downloads.count` | Downloads through links |
| `stats.support_bundles.recipes.builtin.count`, `.instance.count`, `.org.count` | Recipes applied per publisher origin |

Collector UIDs are defined in code, so the key set is bounded. No statistic carries a name, address or label.
