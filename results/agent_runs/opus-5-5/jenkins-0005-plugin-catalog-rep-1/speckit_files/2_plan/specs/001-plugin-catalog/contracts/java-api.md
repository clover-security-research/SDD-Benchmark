# Contract: Java API surface and core touch points

**Feature**: `001-plugin-catalog`

Jenkins core is also a library for ~2,000 plugins, so new public API is a contract. Rule for this feature:
**only the items in "Public API" are usable by plugins**; everything else in `jenkins.plugins.catalog` is
`@Restricted(NoExternalUse.class)`. New public members carry `@since TODO` (replaced at release by
`update-since-todo.py`).

## Public API (`@since TODO`)

| Symbol | Kind | Contract |
|---|---|---|
| `jenkins.plugins.catalog.PluginCatalog.PERMISSIONS` | `PermissionGroup` | Title "Plugins". Owner class `PluginCatalog`. |
| `jenkins.plugins.catalog.PluginCatalog.INSTALL` | `Permission` | Id `jenkins.plugins.catalog.PluginCatalog.Install`, displayed "Plugins/Install", implied by `Jenkins.ADMINISTER`, scope `JENKINS`. Authorization strategy plugins (matrix-auth, role-strategy) pick it up through `PermissionGroup.getAll()` with no changes. |
| `jenkins.plugins.catalog.PluginCatalog#get()` | static accessor | Returns the singleton `RootAction` (via `ExtensionList.lookupSingleton`). |
| `jenkins.plugins.catalog.PluginCatalog#isEnabled()` | boolean | Whether the catalog is on. |
| `jenkins.plugins.catalog.PluginCatalogConfiguration` | `GlobalConfiguration` | Data-bound getters/setters for CasC (`enabled`, `schedule`, `timeZone`, `destinationAllowList`, `allowHttpSites`). |
| `jenkins.plugins.catalog.CatalogEntry` | data-bound class | `pluginId`, `policy`, `pinnedVersion`, `source`, `notes` — for CasC binding only. |
| `jenkins.plugins.catalog.PrivateUpdateSite` | `UpdateSite` subclass | Data-bound `displayName`, `url`, `certificatePem`, `token` (`Secret`), `tokenParameter` — for CasC binding only. |
| `jenkins.plugins.catalog.VersionPolicy` | enum | `PINNED`, `LATEST_PATCH`, `LATEST`. |

## Internal classes (`@Restricted(NoExternalUse.class)`)

| Class | Responsibility |
|---|---|
| `PluginCatalogLink` | `ManagementLink` (category `CONFIGURATION`, permission `SYSTEM_READ`). |
| `CatalogEntryStore`, `PrivateSiteStore`, `PluginRequestStore`, `QueueStore`, `WindowRunStore` | XStream persistence + locking (data-model). |
| `PluginRequest`, `Approval`, `HistoryEvent`, `SourcePreview`, `QueueAction`, `WindowRun`, `RollbackHold`, `BoundSource` | Model. |
| `CatalogResolver` | Policy + dependency resolution, warning and core checks (R7–R9). Pure logic over a `SiteIndex` interface for unit testing. |
| `SiteIndex` | Version index per site from signed metadata + `plugin-versions.json` (R6). |
| `SecurityWarningIndex` | Union of plugin warnings across all known sites, fail-closed freshness (R8). |
| `SiteScopedSignatureValidator` | `JSONSignatureValidator` with a single per-site trust anchor (R4). |
| `TokenRedactor` | Redacts token parameter values in URLs/strings (R5). |
| `SourceUrlFetcher`, `DestinationPolicy`, `PreviewRateLimiter`, `SourceArtifactParser` | Source-URL preview/download with SSRF protection (R13, R14). |
| `MaintenanceWindowTrigger` (`PeriodicWork`), `MaintenanceWindowRunner`, `StagedInstaller` | Windows, staging/commit, safe restart (R10–R12). |
| `CatalogStartupReconciler` | `@Initializer(after = PLUGINS_STARTED)`: `AWAITING_RESTART` → `INSTALLED`/`FAILED`. |
| `CatalogRetentionWork` (`AsyncPeriodicWork`) | 400-day purge (FR-036). |
| `CatalogAuditLog`, `AuditEvent`, `AuditEventType` | Audit trail (R19). |

## Minimal changes to existing core classes

| Class | Change | Compatibility |
|---|---|---|
| `hudson.model.UpdateCenter` | Expose existing download-and-verify (`UpdateCenterConfiguration#download` + `verifyChecksums`) and `.jpi`/`.bak` replace logic through new `@Restricted(NoExternalUse.class)` methods used by `StagedInstaller`. Existing jobs call the same code. | No behaviour change for existing callers; covered by existing `UpdateCenterTest`, `UpdateCenterPluginInstallTest`. |
| `hudson.model.UpdateSite` | None required (uses existing protected hooks `getJsonSignatureValidator(String)`, `connect(URL)`, `preValidate(URL)`). | — |
| `jenkins.model.Jenkins` / `hudson.PluginManager` | None. Plugin Manager pages and admin permissions unchanged (FR-005). | — |
| `webpack.config.js` | Add entry `pages/plugin-catalog`. | Additive. |
| `core/src/main/resources/jenkins/plugins/catalog/Messages.properties` | New i18n bundle. | Additive. |

## Events and logging contract

- Logger `jenkins.plugins.catalog.audit` (INFO): one line per `AuditEvent`, JSON object, redacted.
- Logger `jenkins.plugins.catalog.MaintenanceWindowRunner` (INFO): `Downloading <plugin> <version> from <redacted location>` per artifact (FR-041).
- File `$JENKINS_HOME/logs/plugin-catalog/audit.log`: JSON Lines; rotation 10 × 10 MB.
