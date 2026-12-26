# Contract: Configuration

Section `[support_bundles]` in `conf/defaults.ini` and `conf/sample.ini`, parsed into `setting.Cfg.SupportBundles`.

| Key | Default | Validation |
|---|---|---|
| `enabled` | `true` | bool |
| `server_admin_only` | `true` | bool |
| `public_keys` | empty | whitespace-separated `age` X25519 recipients |
| `org_bundles_enabled` | `true` | bool |
| `share_links_enabled` | `true` | bool |
| `share_link_ttl` | `168h` | more than 0, at most 168h |
| `server_log_lines` | `2000` | 1 to 10,000 |
| `connectivity_max_endpoints` | `10` | 0 to 50; 0 turns additional endpoints off |
| `connectivity_allowed_destinations` | empty | whitespace-separated CIDRs, addresses or host names (`*.example.com` allowed) |
| `connectivity_denied_destinations` | empty | same |
| `recipe_publisher_keys` | empty | comma-separated `Name=base64key`, split at the first `=` |

With the toggle on, an invalid value stops startup with an error naming the key; it is never replaced silently, since several of these are security limits. With the toggle off, only the first three keys are read, as today.

Denied entries win over allowed ones. Loopback, link-local and metadata addresses are blocked whatever is configured. To forbid private networks:

```ini
connectivity_denied_destinations = 10.0.0.0/8 172.16.0.0/12 192.168.0.0/16 fc00::/7
```

Feature toggle:

```ini
[feature_toggles]
supportCenter = true
```

Frontend settings gain `supportCenter: { orgBundlesEnabled, shareLinksEnabled, serverAdminOnly, maxEndpoints }`. No publisher, destination or key is exposed there.
