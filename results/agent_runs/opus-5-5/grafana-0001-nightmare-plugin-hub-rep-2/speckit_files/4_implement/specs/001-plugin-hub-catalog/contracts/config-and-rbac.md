# Contract: Configuration, feature toggle, and RBAC

## Feature toggle

`pkg/services/featuremgmt/registry.go`:

```go
{
    Name:        "pluginHub",
    Description: "Enables Plugin Hub: an account-scoped private plugin catalog with review, signing, and provisioning",
    Stage:       FeatureStageExperimental,
    Generate:    Generate{LegacyGo: true, LegacyFrontend: true},
    Owner:       grafanaCatalogSquad,
    Expression:  "false",
}
```

Regenerate with `make gen-feature-toggles`. The feature is active only when
`pluginHub && licensing.FeatureEnabled("pluginhub")` (FR-044).

## `conf/defaults.ini` (new section; also mirrored, commented out, in `conf/sample.ini`)

```ini
[plugin_hub]
# embedded: this instance hosts the account plane (self-managed, single instance).
# remote: account plane is reached at hub_url (Cloud / multi-instance fleets).
mode = embedded
hub_url =
# Directory for Hub-installed private plugins. Must not be inside [plugins] plugins paths.
install_path = data/plugin-hub
# How often the reconciler checks for updates. Values over 15m are clamped to 15m (FR-033).
reconcile_interval = 15m
fetch_timeout = 120s
max_artifact_size = 256MB
max_extracted_size = 1GB
max_files = 20000
# Explicit proxy for artifact fetches. Environment proxies are ignored.
fetch_proxy =
```

Startup validation (fails fast and logs a clear error, and Plugin Hub stays disabled):

- `install_path` overlaps a `[plugins] plugins` path;
- `mode = remote` with an empty or non-https `hub_url`;
- `[server] root_url` (AppURL) is unset.

Plugin Hub **never** reads or writes `[plugins] allow_loading_unsigned_plugins` (FR-017).

## RBAC (`pkg/registry/apps/pluginhub/accesscontrol.go`)

| Fixed role | Actions | Default grants | Notes |
|---|---|---|---|
| `fixed:pluginhub:reader` | `pluginhub.entries:read` | Viewer | |
| `fixed:pluginhub:publisher` | `pluginhub.entries:read`, `pluginhub.entries:submit` | — | Assigned explicitly |
| `fixed:pluginhub:curator` | `pluginhub.entries:read`, `pluginhub.entries:curate` | — | Description: "Highly privileged: approving a backend plugin lets its code run with Grafana server privileges on every installing stack." |
| `fixed:pluginhub:account-admin` | `pluginhub.entries:read`, `pluginhub.account:admin` | Grafana Admin (embedded mode) | Does **not** include `curate` |
| (existing) `fixed:plugins:maintainer` | `plugins:install` | Grafana Admin if `plugin_admin_enabled` | Install, uninstall, pin, unpin, auto-provision opt-in |

Service identities, which no user role grants:

- `pluginhub-agent`: `installslot`, reads `signingkeys` and `artifactsources`, writes
  `installations/status`, and `pluginhub.templates:materialize`.
- `pluginhub-signer`: decrypts `SigningKey.secure.privateKey` (decrypt allowlist entry).

## Frontend routes (behind `config.featureToggles.pluginHub`)

| Route | Page | Guard |
|---|---|---|
| `/plugins/hub` | Combined catalog (private approved + public) | `pluginhub.entries:read` |
| `/plugins/hub/:pluginId` | Entry detail: versions, install, pin, template preview | read; actions need `plugins:install` |
| `/plugins/hub/submit` | Submit form | `pluginhub.entries:submit` |
| `/plugins/hub/review` | Review queue | `pluginhub.entries:curate` |
| `/plugins/hub/review/:name` | Review screen with diff and backend warning | `pluginhub.entries:curate` |
| `/plugins/hub/settings` | Keyring, sources, internal IDs, air-gap, concurrency | `pluginhub.account:admin` |
| `/plugins/hub/stack` | This stack's installations and auto-provision opt-in | `plugins:install` |
