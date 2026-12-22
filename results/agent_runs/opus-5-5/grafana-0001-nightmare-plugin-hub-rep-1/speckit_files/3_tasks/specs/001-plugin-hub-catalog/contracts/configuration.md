# Contract: Configuration (`conf/defaults.ini`)

```ini
[plugin_hub]
# The namespace that owns the account catalog, keyring and allowed sources.
# Self-managed default: the default org namespace. Cloud: set by deployment.
account_namespace = default

# Directory for Hub-installed plugins. Registered as its own plugin source.
# Its trust root rules are in contracts/signing-and-verification.md.
install_path = ${paths.data}/plugins-hub

# Background reconciler resync period. Watch events also trigger reconciliation immediately.
reconcile_interval = 5m

# Per-account cap on concurrent artifact downloads and installs (FR-016).
max_concurrent_installs = 10

# Archive size cap (bytes, uncompressed).
max_archive_bytes = 536870912

# When true, Hub never contacts public endpoints (catalog listing, key sync, telemetry) (FR-041).
air_gapped = false
```

Feature gating also requires both of these:

- the `[feature_toggles] pluginHub = true` toggle (`pkg/services/featuremgmt/registry.go`)
- a license with the `pluginhub` feature (`licensing.FeatureEnabled("pluginhub")`)
