# Contract: Configuration

All settings are in the existing `[support_bundles]` section of `conf/defaults.ini` (documented in `conf/sample.ini`
too), read with `cfg.SectionWithEnvOverrides("support_bundles")`. Environment variables follow the usual form, for
example `GF_SUPPORT_BUNDLES_SHARE_LINKS_ENABLED`.

| Key | Default | Type | Meaning |
|---|---|---|---|
| `enabled` | `true` | bool | Existing. Turns off the whole feature. |
| `server_admin_only` | `true` | bool | Existing. Controls **instance** access (Server admin → Support, instance bundles, instance recipes) (FR-043). |
| `public_keys` | `""` | string | Existing. age recipients. Archives are encrypted, and viewer and file routes are not available. |
| `org_bundles_enabled` | `true` | bool | **New.** Grants the roles to org Admins and enables Administration → Support (FR-042, FR-044). |
| `share_links_enabled` | `true` | bool | **New.** FR-028. When `false`, create returns `403` and every lookup returns `unavailable`. |
| `share_link_lifetime` | `168h` | duration | **New.** Fixed link lifetime (FR-025). Min `1h`, max `720h`. Values out of range are clamped and logged. |
| `server_log_lines` | `2000` | int | **New.** Ring buffer capacity (FR-016). Min 100, max 50000. |
| `connectivity_max_endpoints` | `10` | int | **New.** FR-012. Max 50. |
| `connectivity_private_allow_list` | `""` | string | **New.** Separated by spaces or commas: hostnames (`proxy.corp.example`), wildcards (`*.corp.example`) or CIDRs (`10.20.0.0/16`). Private-network destinations for **org** bundles are allowed only if they match (FR-013). This never allows loopback, link-local, unspecified or multicast addresses. |
| `recipe_publishers` | `""` | string | **New.** Instance publishers: `Display Name=<public key>;Other Name=<public key>`. PEM keys must be given in base64-raw form here. |
| `recipe_poll_interval` | `15s` | duration | **New.** HA reconcile interval for log level overrides and recipe steps. Min `5s`, max `60s`. |

Feature toggle: `[feature_toggles] supportCenter = true|false`. Default `false` in 13.4, `true` in 13.5, removed in 13.6.

With `supportCenter` off, none of the new keys is read. They have no effect.
