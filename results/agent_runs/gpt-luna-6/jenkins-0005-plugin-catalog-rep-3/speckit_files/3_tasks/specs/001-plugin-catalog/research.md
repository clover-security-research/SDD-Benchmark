# Research: Plugin Catalog & Self-Service Requests

## Jenkins implementation context

- The implementation belongs in `core`: plugin management and update-center behavior already lives in `core/src/main/java/hudson/PluginManager.java`, `core/src/main/java/hudson/model/UpdateCenter.java`, and `core/src/main/java/hudson/model/UpdateSite.java`.
- `UpdateCenter` owns the persisted ordered site list. Its first-match plugin lookup follows that order, so source priority can be kept consistent for plugins and dependencies without creating a second resolver.
- `UpdateSite` supplies the metadata signature-validation flow, proxy-aware connection hook, metadata data model, and plugin lookup. Private-site trust must be implemented in an isolated subclass/validator; the default Jenkins update-site trust path must remain unchanged.
- `UpdateCenter.InstallationJob` and `DownloadJob` already provide download, install, checksum, and status behavior. `PluginManager` contains dependency and plugin-install logic. The plan reuses these paths and limits custom download behavior to external plugin-file URLs that are not represented by update-site metadata.
- `UpdateSiteWarningsConfiguration` and `UpdateSite.Warning` expose active warning information. The catalog must evaluate the requested target version and dependency target versions rather than relying only on the administrative monitor's installed-version view.
- `Jenkins.safeRestart(String)` provides the quiet-down/restart path that waits for running builds. The catalog should invoke it once after a completed action batch.
- `GlobalConfiguration`, `XmlFile`, XStream, `Saveable`, `SaveableListener`, and `Secret` are the existing core persistence patterns. `ProxyConfiguration.newHttpClient()` / `newHttpRequestBuilder(URI)` provides a current proxy-aware option for new bounded HTTP reads.
- `PluginsLink` is the existing `ManagementLink` precedent, with its Jelly UI under `core/src/main/resources/hudson/PluginManager/`. Stapler mutation methods use explicit permission checks and POST requirements. Core UI is Jelly with the shared JS/SCSS assets under `src/main/`.
- Core tests use Maven/JUnit 5 and Jenkins test harness; shared JavaScript tests use Vitest (`package.json`).

## Decisions

### 1. Implement as a built-in core feature

**Decision**: Add Java domain and controller types under `jenkins.plugins.catalog`, a `ManagementLink` entry in `jenkins.management`, and Jelly resources under `core/src/main/resources/jenkins/plugins/catalog/`.

**Rationale**: Catalog actions need direct access to the in-process controller's permission model, plugin manager, update center, safe restart, and persisted state. A separate plugin/module would create unnecessary integration boundaries and cannot preserve built-in Plugin Manager semantics as directly.

**Alternatives considered**: A separate Jenkins plugin or a wholly new module. Both add packaging and lifecycle overhead for controller-wide behavior that belongs beside Jenkins core plugin management.

### 2. Reuse the ordered `UpdateCenter` site list

**Decision**: Keep `UpdateCenter.getSites()` as the canonical source order. Add private catalog sites in the required position before the Jenkins-project update site while preserving the order and configuration of pre-existing sites. Use the same first-match rule for dependencies.

**Rationale**: The existing `UpdateCenter.getPlugin` lookup already selects the first matching site. Maintaining one ordered list avoids inconsistencies between catalog selection and normal Jenkins plugin resolution.

**Alternatives considered**: A catalog-only source resolver that ignores UpdateCenter order, or rebuilding the full site list on enablement. Those approaches can cause a plugin or dependency to resolve from a different site than Jenkins' existing behavior and risk changing existing site configuration.

### 3. Add isolated private-site signature validation

**Decision**: Represent catalog private sources with a private `UpdateSite` subtype/validator that pins the registered signing certificate. Do not modify the Jenkins-project validator or relax signature checks for existing sites.

**Rationale**: `UpdateSite` already routes metadata through signature validation and offers source connection hooks. Per-site trust data confines private certificate checks without changing public trust behavior.

**Alternatives considered**: Globally changing `UpdateSite` validation or accepting unverified private metadata. The first risks breaking existing sites; the second violates the feature's trust requirement.

### 4. Persist configuration and history in Jenkins home

**Decision**: Use a dedicated XML-backed catalog configuration/store and Jenkins save notifications. Keep append-only events for mutations and decisions; store private query credentials using Jenkins `Secret` and never put them in page models, audit detail, or exports.

**Rationale**: Jenkins core is configured and backed up as XML in `$JENKINS_HOME`; using its persistence APIs keeps behavior compatible with controller restart and existing operational conventions. Separate catalog history from `UpdateCenter` configuration avoids coupling requests and approvals to source configuration lifecycle.

**Alternatives considered**: A new database dependency or overloading UpdateCenter's XML with all request and audit records. A database would add deployment/migration burden; overloading UpdateCenter would mix independent lifecycles and risk large site configuration files.

### 5. Preserve safe plugin installation semantics

**Decision**: Resolve versions and dependencies, then submit work through UpdateCenter installation/download jobs when compatible; implement a bounded custom artifact job for direct plugin-file requests. Compute SHA-256 and record source, URL, outcome, request linkage, actor, and timestamps. Batch completion triggers Jenkins safe restart once.

**Rationale**: Existing jobs already implement plugin download/install and lifecycle status. Direct file URLs need a narrow path to fulfill the source URL requirement, while checksum and audit metadata are catalog-level concerns. Safe restart already quiets down and waits for builds.

**Alternatives considered**: Writing plugin archives directly into the plugin directory or restarting per plugin. Direct file replacement bypasses Jenkins checks and status; repeated restarts would be disruptive and conflict with the window target.

### 6. Use separate catalog permissions and explicit endpoint checks

**Decision**: Define a steward/reviewer permission, with administrator bypass, and use explicit checks for each POST action. Administrator-only actions remain catalog enable/disable, catalog entry/policy management, maintenance configuration, general Apply now, and all existing full Plugin Manager actions. Page reads allow Jenkins read or system-read.

**Rationale**: The feature delegates request review and plugin queue operations while the existing Plugin Manager remains admin-only. Jenkins permission checks must be applied on the server, not inferred from hidden controls.

**Alternatives considered**: Requiring `ADMINISTER` for all catalog writes or reusing a broad existing permission without role semantics. The former defeats self-service; the latter can unintentionally expose more power than the spec grants.

### 7. Bound and validate remote fetches

**Decision**: Use Jenkins proxy-aware HTTP facilities, HTTP(S)-only URLs, 20-second total timeout, a 5 MB response cap, a 2 KB diagnostic cap, safe redirect revalidation, and no URL-embedded credentials. Enforce metadata signature validation for private update sites and repeat warning checks immediately before artifact installation.

**Rationale**: These controls implement the response limits, proxy requirement, source integrity, and warning requirements while constraining redirects and malformed inputs. Controller egress policy remains the operator's network boundary for legitimate internal sources.

**Alternatives considered**: Unbounded `URLConnection` reads and automatic redirects. They can hang request processing, exceed memory limits, or move a validated request to an unintended destination.

### 8. Make weekly maintenance windows controller-local

**Decision**: Admin configures weekday and start time; recurring trigger uses the controller's configured time zone. No catalog-specific time-zone selector or notification integration is added. Keep queued actions visible and paused while catalog is disabled.

**Rationale**: This resolves unspecified schedule granularity in a simple manner and directly follows the specification's assumption that the controller time zone applies. Pausing preserves user intent and auditability when a catalog is temporarily disabled.

**Alternatives considered**: Per-user or per-window time zones, arbitrary cron language, or deleting queued work on disable. These increase configuration burden or destroy visible work without a requirement.

### 9. Retain history for review and export safely

**Decision**: Keep attributable events and completed action/request details for at least 400 days, retaining active requests/actions longer; prune only expired terminal records. Export request approval history as CSV with correct escaping.

**Rationale**: The 400-day requirement applies to completed action history and acceptance criteria also require reviewable approval and edit history. A single retention rule is predictable and supports audit review.

**Alternatives considered**: Retaining only action rows or pruning event records immediately. This would not support request approval/edit history review.

## Assumptions closed

- A requester may provide one approval only if independently granted the reviewer permission; the second approval must be from another stable user identity.
- Request edits retain prior approvals, and each edit is represented as a new history event.
- A required dependency need not be a catalog entry when it is included in an approved action, but it receives the same signature, warning, source, and checksum controls.
- Disabling catalog execution pauses catalog actions and scheduled evaluation; it does not uninstall plugins or remove persisted request/action history.
- The repository constitution is unratified template text; no additional project constraints were inferred from its placeholders.
