# Contract: declarative configuration shape (FR-047)

The integration plugin is out of scope; core exposes `@Symbol`-annotated `Describable`s with `@DataBoundConstructor`/`@DataBoundSetter` so the following shape round-trips. Secrets are exported only as encrypted `Secret` values.

```yaml
unclassified:
  pluginCatalog:
    enabled: true
    maintenanceWindow: "H 5 * * 1"      # CronTab syntax, controller time zone
    entries:
      - pluginId: git
        policy: LATEST_PATCH             # PINNED | LATEST_PATCH | LATEST
        notes: "Core SCM"
      - pluginId: credentials
        policy: PINNED
        version: "1337.v60b_d7b_c7b_c9f"
    sites:
      - id: acme-internal
        name: Acme internal
        url: https://repo.example.com/update-center.json
        certificate: |
          -----BEGIN CERTIFICATE-----
          …
        token: "${ACME_TOKEN}"
        tokenParameter: token
```

Validation errors (bad cron, PINNED without version, token with http URL) fail configuration load with a clear message and leave prior state intact.
