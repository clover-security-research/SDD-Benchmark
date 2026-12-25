# Phase 0 Research: Plugin Catalog & Self-Service Plugin Requests

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-24

Each decision below is Decision / Rationale / Alternatives considered. Facts about the codebase were checked by reading the source in `core/src/main/java` and `core/src/test/java`. No question was left as NEEDS CLARIFICATION; the one unresolved product question (R1) is recorded as a risk with a default.

## D1. Where the feature lives

**Decision**: A new package `jenkins.plugins.catalog` in `core/`, with additive hooks into `hudson.model.UpdateCenter`, `hudson.model.UpdateSite` and `hudson.PluginManager`.

**Rationale**: `Plugins/Install` is a core permission in the same group model as `Overall/Manage` (`Jenkins.PERMISSIONS`, `Jenkins.MANAGE`, `Jenkins.SYSTEM_READ`). The feature has to reuse the update center's download, checksum, `.bak` and restart code, which is core-internal.

**Alternatives considered**:
- *A separate plugin.* Rejected: it would need to duplicate installer and restart code or depend on internals that are not stable API, and it would make FR-041 harder to guarantee.
- *Only UI pages over the existing Plugin Manager.* Rejected: approvals, version policies, windows, queue and audit have no existing model.

## D2. Version history for *Latest patch*, *Latest* and rollback (risk R1)

**Finding**: Update-site metadata in this codebase exposes one published version per plugin (`UpdateSite.Plugin.version`). A search of `core/src/main/java` and `core/src/test/java` finds no `previousVersion`, `previousTimestamp` or version-list field. So the site does not, by itself, list older versions.

**Consequence**: *Latest patch* ("the newest version that shares major and minor with the pinned or installed version") and the rollback picker ("any version the site still lists", FR-032) cannot be fully satisfied from the standard metadata alone.

**Decision**: Introduce a `VersionSource` abstraction in `jenkins.plugins.catalog` with two inputs, used in this order:
1. The version currently published by the site's metadata (always available).
2. An optional list of additional versions, read from the site's metadata when the site publishes one (a field name to be fixed with the metadata owners; reading it is optional and degrades gracefully).

When neither gives a version that satisfies a policy, the entry is shown as *Policy cannot be resolved* (spec edge case) and the rollback picker offers only the versions actually listed. The metadata format is not changed by this feature.

**Rationale**: It keeps the feature working on today's metadata, matches the spec's own fallback rules for unresolvable versions, and avoids inventing a metadata format inside core.

**Alternatives considered**:
- *Change the metadata format.* Rejected for v1: it affects every update site and every mirror.
- *Query Maven repositories for the version list.* Rejected: the spec scopes out a new source of truth, and the update site is the trust anchor.

**Action for product**: Confirm whether private sites will publish multiple versions. If not, *Latest patch* on private sites behaves as *Pinned* in practice and rollback needs a prior `.bak`. This is flagged in the spec's review notes.

## D3. Private site signatures (FR-006, FR-007)

**Decision**: `PrivateUpdateSite extends hudson.model.UpdateSite` and overrides `getJsonSignatureValidator(String name)`, which is an existing extension point (`@since 2.21`), so that the metadata is verified against the site's registered PEM certificate. The default Jenkins site keeps the default validator.

**Rationale**: `UpdateSite.verifySignatureInternal` already delegates to `getJsonSignatureValidator`. A subclass needs no change to the signature code path, and the default site is untouched.

**Alternatives considered**:
- *Add a per-site certificate field to the base `UpdateSite`.* Rejected: it would change behaviour for existing sites (FR-012 requires them to keep working unchanged).
- *Disable signature checks for private sites.* Rejected: it violates FR-007.

## D4. Site order and precedence (FR-008)

**Decision**: Use the update center's existing site list order as the single source of precedence. Private sites are inserted at the top by default and can be reordered. The Sites page reorder uses move-up and move-down buttons as the keyboard-accessible equivalent to drag-and-drop, which FR-008 allows.

**Rationale**: The update center already resolves plugins from sites in list order, so the precedence rule in the spec (higher site wins) matches current behaviour.

**Alternatives considered**: a separate precedence field. Rejected as a second source of truth.

## D5. Downloading, verifying and installing (FR-025, FR-028, FR-031)

**Decision**: The runner creates the update center's `InstallationJob` for each resolved action and reuses `UpdateCenter.verifyChecksums(...)` (currently package-private). The change is a small, additive accessor marked `@Restricted(NoExternalUse.class)`. Downloads are logged at INFO with plugin, version and URL (FR-031).

**Rationale**: Checksums (SHA-512, SHA-256, SHA-1 when present), the `.bak` backup and the downgrade path are already implemented and tested. Reusing them keeps behaviour identical to Manage Jenkins → Plugins (FR-041).

**Alternatives considered**: a parallel downloader in the new package. Rejected: it would drift from the update center's safety behaviour.

## D6. Rollback (FR-032, FR-033)

**Decision**: Rollback restores the `.bak` file when it exists, using the update center's downgrade path (`PluginManager` downgrade code). If no `.bak` exists, the rollback target is picked from the versions the site lists (D2). *Roll back now* runs the same job immediately, then follows the safe-restart rule.

**Rationale**: The `.bak` mechanism already holds the previous version of each plugin the update center replaced, which is exactly the spec's first rollback case.

**Alternatives considered**: keeping the catalog's own copy of every version. Rejected: storage cost and a second copy of plugin archives.

## D7. Maintenance window scheduling (FR-024, FR-030)

**Decision**: `MaintenanceWindowWork extends hudson.model.PeriodicWork` with a one-minute recurrence. Each tick checks `hudson.scheduler.CronTabList` (five-field cron) against the controller's default time zone and starts the runner if the window fires. **Apply now** calls the same runner entry point. A running window is guarded by a lock so two windows cannot overlap.

**Rationale**: `CronTabList` is the existing cron implementation used by build triggers (same syntax), and `PeriodicWork` is the existing timer base class.

**Alternatives considered**: a per-window `Timer.schedule` task. Rejected: it does not survive a changed cron setting without extra bookkeeping.

## D8. Safe restart (FR-029, FR-033)

**Decision**: After a window's installs and rollbacks finish, the runner triggers the existing safe-restart path (the code behind *Restart when no jobs are running*). It waits for running builds, as the spec requires.

**Rationale**: The spec asks for exactly today's behaviour. Reusing it avoids a second restart mechanism.

## D9. Permissions and matrix (FR-038, FR-039, FR-040)

**Decision**: `PluginCatalog.PERMISSIONS = new PermissionGroup(PluginCatalog.class, Messages._PluginCatalog_Permissions_Title())` and `PluginCatalog.INSTALL = new Permission(PERMISSIONS, "Install", ..., Jenkins.ADMINISTER, PermissionScope.JENKINS)`. The `impliedBy` is `Jenkins.ADMINISTER`, so administrators hold it implicitly, as with the other Jenkins permissions. Read-only pages use `Jenkins.READ` for the Queue, catalog list, Sites list and history, and `Jenkins.SYSTEM_READ` for the full read-only view. Administration pages use `Jenkins.ADMINISTER`.

**Rationale**: The existing `PermissionGroup` pattern is used by `Computer`, `View` and `SCM`. `PermissionScope.JENKINS` is the right scope for a controller-wide permission.

**Alternatives considered**: reusing `Jenkins.MANAGE`. Rejected: the spec requires `Plugins/Install` to be independent of `Overall/Manage`.

## D10. Persistence, locking and retention (FR-002, FR-036, FR-037)

**Decision**:
- Settings, entries, requests and actions are stored with `hudson.XmlFile` under `$JENKINS_HOME/plugin-catalog/`. Writes use the existing atomic-write helpers.
- Each record has an optimistic `version` field. A save with a stale version is refused with a message that the entry changed (spec edge case).
- Audit records are appended as JSON Lines to `audit.log` in the same directory, one record per event (FR-037).
- Retention: queue and history entries older than 400 days are dropped during the daily prune. Audit records follow the same 400-day retention, as the spec's Assumptions state.
- The token is a `hudson.util.Secret`. Forms render an empty password field and never the stored value (FR-011).

**Rationale**: The data is many small, append-heavy records, which suits per-record files and an append-only log better than one global configuration document.

**Alternatives considered**:
- *`GlobalConfiguration` for everything.* Rejected: a whole-document rewrite per event, and no per-record retention.
- *A relational database.* Rejected: Jenkins core has no database layer; adding one is out of proportion to the feature.

**Risk R2**: Pruning audit records at 400 days may conflict with compliance needs. The spec's Assumptions say audit follows the same retention "unless the controller's own log policy is stricter", so a longer retention is a configuration decision for the owner. It is flagged, not decided here.

## D11. Source URL preview (FR-014 to FR-016, FR-044)

**Decision**: `SourceUrlPreviewer` accepts only `http` and `https`, opens connections with `hudson.ProxyConfiguration.open(...)`, follows redirects, and enforces a 20-second overall deadline and a 5 MB read limit. It recognises an update-site JSON file (reusing the update center's metadata parsing) and a plugin archive (reading the manifest). Anything else, including an HTML login page or a 404, yields an error preview with the HTTP status, content type and the first 2 KB of the response.

**Rationale**: Reuses the proxy and parsing already used for update sites, and bounds the requester-visible output (the spec's flagged risk).

**Alternatives considered**: a generic HTTP client library. Rejected: it would bypass the configured proxy (FR-044).

**Risk R3**: The preview reveals up to 2 KB of an arbitrary response to any `Overall/Read` user (flagged in the spec's review notes). The optional host allow-list in `CatalogSettings` is the mitigation. Its default (empty, so any reachable host) follows the spec's Assumptions and is for the security reviewers to confirm.

## D12. User interface (FR-045, FR-046)

**Decision**: Stapler actions and Jelly views under `jenkins/plugins/catalog/PluginCatalog/`, using the existing Plugin Manager components and the `f:` form tag library. Status is shown as text with the state name, never colour alone. All controls are reachable by keyboard.

**Rationale**: The spec requires existing components. Keeping to them also keeps WCAG 2.1 AA review simpler.

## D13. Testing approach

**Decision**: JUnit 5 with the Jenkins test harness. Unit tests for policy resolution, cron firing, approval rules and retention. Integration tests for the window (`JenkinsRule` plus a local HTTP server serving signed metadata and an archive). UI tests with the harness's web client for role-based page access. Fixtures are generated in tests; the test certificate is generated, not checked in as a secret.

**Rationale**: It matches `UpdateCenterTest` and the rest of `core/src/test`.

## Open items handed to implementation and product

| ID | Item | Owner | Default taken |
|---|---|---|---|
| R1 | Whether private sites publish version history | Product (PM) | Work with the current published version; history is optional |
| R2 | Audit retention vs. compliance | Product and security | 400 days, as the spec's Assumptions |
| R3 | Default host allow-list | Security reviewers | Empty (any reachable host) |
| R4 | Exact name of the optional version-list field in metadata | Metadata owners | To be fixed when R1 is answered |
