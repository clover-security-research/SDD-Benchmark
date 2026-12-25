# Contract: Configuration-as-code shape

**Feature**: [../spec.md](../spec.md) | **Requirement**: FR-047 | **Research**: [R12](../research.md)

Core exposes the feature's configuration through `@DataBoundConstructor` / `@DataBoundSetter` so that a configuration-as-code (CasC) plugin can bind it. The CasC schema is owned by the `configuration-as-code` plugin, which is **outside this repository**. This document defines the shape core will expose. Release owners must confirm the CasC change ships in the same release (open item in research.md).

## YAML shape (illustrative)

```yaml
jenkins:
  pluginCatalog:
    enabled: true
    latestPolicyEnabled: false
    maintenanceWindowCron: "H 2 * * 1-5"    # controller time zone
    entries:
      - pluginId: "git"
        policy: "PINNED"
        pinnedVersion: "5.7.0-nw3"
        notes: "Internal build from northwind-plugins"
      - pluginId: "pipeline-graph-view"
        policy: "LATEST_PATCH"
    sites:
      - name: "northwind-plugins"
        url: "https://plugins.example.com/update-center.json"
        signingCertificate: "${NORTHWIND_SIGNING_CERT}"
        tokenParameter: "token"
        # accessToken is a secret reference, never a literal in YAML
        accessToken: "${NORTHWIND_UPDATE_TOKEN}"
```

## Rules

- `entries` are applied as admin-level entries (`addedBy = configuration-as-code`), so they appear in the audit log as `entry.added` with actor `configuration-as-code`.
- `policy: LATEST` is rejected unless `latestPolicyEnabled: true`.
- `pinnedVersion` is required for `PINNED`.
- `accessToken` must be a secret reference. A literal value is rejected when the configuration is loaded.
- Sites declared here are treated as administrator-created sites with the same rules as UI-created sites (FR-006 fields, ordering by list position).
- `maintenanceWindowCron` is validated with the same parser as the UI. An invalid value fails the configuration load with a message.
- Enabling the feature through configuration also writes `catalog.enabled` to the audit log.
