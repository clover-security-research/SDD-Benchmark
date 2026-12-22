# Contract: On-disk configuration (JENKINS_HOME)

**Feature**: `001-plugin-catalog-requests` | Requirements: spec assumption on JCasC, FR-011, FR-030

All files are written atomically through `hudson.XmlFile` (`AtomicFileWriter`). XStream aliases are registered, so element names stay stable if classes move. Downstream tooling (JCasC, backups) may rely on the element names below. Unknown elements are ignored when loading (core XStream2 behaviour).

| File | Owner class | Content |
|---|---|---|
| `jenkins.plugins.catalog.PluginCatalogConfiguration.xml` | `PluginCatalogConfiguration` | `<enabled>`, `<seeded>`, `<maintenanceWindow>`, `<hideLatestPolicy>`, `<sourceUrlAllowList><string>…`, `<nextRequestId>` |
| `plugin-catalog/entries.xml` | `CatalogStore` | `<pluginCatalogEntries><entry pluginId="…"><policy>LATEST_PATCH</policy><pinnedVersion/><previousPolicy/><boundSiteId>default</boundSiteId><sourceUrl/><notes/><addedBy/><addedAt/><originRequestId/></entry>…` |
| `plugin-catalog/requests/<id>.xml` | `RequestStore` | One `<pluginRequest>` per file with all fields from data-model §4, including `<events>`. |
| `plugin-catalog/queue.xml` | `InstallQueue` | `<pluginCatalogQueue><nextId/><actions><action>…` |
| `hudson.model.UpdateCenter.xml` (existing) | `UpdateCenter` | Adds `<site class="jenkins.plugins.catalog.sites.PrivateUpdateSite">` elements containing `<id>`, `<url>`, `<displayName>`, `<certificatePem>`, `<token>{encrypted Secret}</token>`, `<tokenParameter>`, `<owner>`, `<createdAt>`, `<convertedFromLegacy>`. Existing `<site>` elements are untouched (FR-012). |
| `updates/<siteId>.versions.json` | `CatalogVersionIndex` | Cached version index (research R7). |
| `logs/plugin-catalog/audit.<n>.log` | `CatalogAuditLog` | See [audit-log.md](./audit-log.md). |

## Invariants

- `<token>` only ever contains `Secret.getEncryptedValue()`. A plain-text value that arrives through JCasC or a hand edit is encrypted on the next save (standard `Secret` behaviour).
- Disabling the catalog changes only `<enabled>`. Nothing else is deleted (US3-AS3).
- Downgrade safety: an older core that does not know `PrivateUpdateSite` logs an unreadable `<site>` element and drops it, so the other sites keep working. This is the standard XStream2 `RobustReflectionConverter` behaviour, which is acceptable.
