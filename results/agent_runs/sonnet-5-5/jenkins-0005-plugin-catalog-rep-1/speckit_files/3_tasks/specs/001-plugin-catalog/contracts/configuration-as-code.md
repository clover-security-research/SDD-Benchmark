# Contract: Configuration as code

Exposed with `@Symbol("pluginCatalog")` on `PluginCatalog`, via data-bound setters (no JCasC dependency in core).

```yaml
unclassified:
  pluginCatalog:
    enabled: true
    maintenanceWindow: "H 3 * * 0"
    allowedFetchHosts: ["artifacts.example.com"]
    entries:
      - { pluginId: git, policy: LATEST_PATCH, notes: "approved" }
    privateSites:
      - { id: northwind, displayName: Northwind, url: "https://…/update-center.json", certificate: "-----BEGIN CERTIFICATE-----…", token: "${NW_TOKEN}", tokenParam: token }
```

Secrets are exported as `Secret`, and never as plain text.
