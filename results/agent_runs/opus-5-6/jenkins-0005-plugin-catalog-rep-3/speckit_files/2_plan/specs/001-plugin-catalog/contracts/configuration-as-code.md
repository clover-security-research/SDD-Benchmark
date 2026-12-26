# Contract: Configuration as Code

Exposed through `@Symbol("pluginCatalog")`, data-bound constructors and setters. Core gets no dependency on the
configuration-as-code plugin. The descriptor is in the Security category, so it appears under `security`.

```yaml
security:
  pluginCatalog:
    enabled: true
    schedule: |
      TZ=Europe/Berlin
      H 2 * * 6
    allowedInternalHosts:
      - "artifacts.example.internal"
    privateSites:
      - id: "northwind"
        name: "Northwind plugins"
        address: "https://nexus.example.internal/update-center.json"
        certificate: "${NORTHWIND_CERT}"
        token: "${NORTHWIND_TOKEN}"
        tokenParameter: "token"
        owner: "priya"
    entries:
      - pluginId: "git"
        policy: LATEST_PATCH
        approvedVersion: "5.7.0-nw3"
        source:
          kind: PRIVATE_SITE
          id: "northwind"
        notes: "Internal build"
```

- Counts as administrator action: sites are confirmed, any policy is allowed, and it is audited (as `SYSTEM`).
- Validation is the same as in the interface and failure stops the configuration from applying. References from entries to
  sites are checked once all configuration has loaded; an unknown site gives *Source unavailable*, never another source.
- Entries and sites are merged by `pluginId` and `id`. Listed ones are overwritten, unlisted ones kept. Pins listed here are
  therefore restored on each load, although this never downgrades an installed plugin.
- `SOURCE_LINK` is not accepted as a source: such files need the review flow.
- On export, `token` is encrypted (`Secret`). Request, queue and hold data are not exported.
