# Contract: Configuration as code

Core exposes `PluginCatalogConfiguration` through data-bound properties. The configuration-as-code plugin ships any extra support separately.

```yaml
security:
  pluginCatalog:
    enabled: true
    window: "TZ=Europe/Amsterdam\nH 2 * * 6"
    latestPolicyAllowed: false
    allowedHosts:
      - "plugins.internal.example.com"
    sites:
      - uuid: "6f0f2f0e-3d0b-4b5a-9f0a-0f6f6d1c2b11"
        name: "northwind-plugins"
        url: "https://repo.example.com/jenkins/update-center.json"
        certificate: "${NORTHWIND_CERT}"
        token: "${NORTHWIND_TOKEN}"
        owner: "priya"
    entries:
      - pluginId: "git"
        policy: LATEST_PATCH
        approvedVersion: "5.7.0-nw3"
        source:
          privateSite:
            siteUuid: "6f0f2f0e-3d0b-4b5a-9f0a-0f6f6d1c2b11"
      - pluginId: "structs"
        policy: PINNED
        approvedVersion: "362.va_b_695ef4fdf9"
        source:
          existingSite:
            siteId: "default"
```

- Applying configuration counts as an administrator action. The validation rules in [data-model.md](../data-model.md) apply, and one invalid value rejects the whole catalog section.
- When `entries` or `sites` is present, it replaces that list. When absent, the saved list is kept.
- First activation adds *Pinned* entries only for installed plugins that `entries` doesn't list.
- Tokens are `Secret` values, so exports contain only encrypted text.
- Give each site a fixed `uuid`. Without one, identity is kept only while name and address stay the same.
- Requests, the queue, runs and rollback holds are data, not configuration. They are neither exported nor reset by a reload.
