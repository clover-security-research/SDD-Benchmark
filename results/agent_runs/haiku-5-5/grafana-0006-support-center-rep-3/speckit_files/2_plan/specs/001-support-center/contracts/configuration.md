# Contract: Configuration and Feature Toggle

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md) R-15

## 1. Feature toggle

| Name | Stage | Default | Rule |
|---|---|---|---|
| `supportCenter` | Public preview | Off in the 13.4 nightly; on for public preview in 13.5 | Removed at GA in 13.6 (FR-038). Registered in `pkg/services/featuremgmt/registry.go`. Regenerate with `make gen-feature-toggles`. |

When the toggle is off:
- every new route returns 404;
- the Organization page and the anonymous share page are not registered;
- the existing `/support-bundles` page and API keep their current behaviour.

## 2. `[support_bundles]` section

The section already exists in `conf/defaults.ini` with `enabled`, `server_admin_only` and `public_keys`. The keys below are added (FR-039). Every key is read with `cfg.SectionWithEnvOverrides("support_bundles")`, so environment overrides follow the usual `GF_SUPPORT_BUNDLES_*` pattern.

| Key | Type | Default | Validation | Meaning |
|---|---|---|---|---|
| `org_bundles_enabled` | bool | `true` | none | Allows organization-scoped bundles and the Organization page. When `false`, only instance-wide bundles exist. |
| `share_links_enabled` | bool | `true` | none | Allows creating share links. When `false`, creation is refused and access through existing links is refused too (see note below). |
| `share_link_ttl` | duration | `168h` | `> 0` and `<= 168h` | Lifetime of a share link from its creation (FR-022). Downloads never extend it. |
| `server_log_lines` | int | `2000` | `1` to `10000` | Log excerpt size at the current level (FR-012). Takes effect after restart (research R-05). |
| `connectivity_max_endpoints` | int | `10` | `0` to `10` | Maximum extra URLs per bundle (FR-009). `0` disables the endpoints input. |
| `recipe_publisher_keys` | string | empty | whitespace-separated base64 Ed25519 public keys, each 32 bytes | Instance-wide publishers (FR-026). Invalid keys fail startup. |

**Note on `share_links_enabled = false`**: the choice here is that turning sharing off refuses access through all existing links at once, rather than letting them run out. This is the conservative reading of "no further access" for a security control. It is recorded for product review.

Invalid values fail startup with a message that names the key.

## 3. Example

```ini
[support_bundles]
enabled = true
server_admin_only = true
public_keys = ""

org_bundles_enabled = true
share_links_enabled = true
share_link_ttl = 168h
server_log_lines = 2000
connectivity_max_endpoints = 10
recipe_publisher_keys = ""
```

Environment form: `GF_SUPPORT_BUNDLES_SERVER_LOG_LINES=2000`.

## 4. Permissions configuration

No new configuration key. Roles are fixed registrations in `supportbundlesimpl/access.go` (research R-09):
- `fixed:support.bundles:reader`, `fixed:support.bundles:writer`: granted to `OrgAdmin` always, and to `GrafanaAdmin`;
- `fixed:support.bundles:sharer` (new): `OrgAdmin` and `GrafanaAdmin`;
- `fixed:support.publishers:writer` (new): `OrgAdmin` and `GrafanaAdmin`.

Instance-scope creation is still governed by `server_admin_only` in the scope gate.

## 5. Settings exposed to the frontend

`frontend_settings.go` already exposes `supportBundlesEnabled`. The new frontend needs `supportCenter` (read through the feature toggle settings) and the effective `org_bundles_enabled`, `share_links_enabled`, `connectivity_max_endpoints` and `server_log_lines`, so the form can show the limits without hard-coding them. These are added to the same settings payload. They carry no secrets.
