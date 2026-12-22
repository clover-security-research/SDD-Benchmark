# Research — Plugin Catalog

## Jenkins integration and persistence

- **Decision.** Use a core extension in `jenkins.plugincatalog`, a security-category `GlobalConfiguration`, a Stapler root action, Jelly views with localized messages, and Jenkins-native XML storage. Commit approval, catalog entry and queue intent in one atomic snapshot with `XmlFile`, then dispatch from the saved intent.
- **Rationale.** The repository already uses XStream-backed controller configuration and Stapler/Jelly management pages. A single writer and recoverable queue intent close the concurrency gap between second approval and execution. Fetch outside the write lock, then verify the request revision or execution generation before committing.
- **Alternatives considered.** Independent XML files would need transaction recovery across files. A database or separate service adds deployment and restart dependencies.

## Authorization

- **Decision.** Define Plugins/Install with Overall/Administer implication and check it explicitly in the catalog service and Stapler handlers. Check read access, ownership and administrator-only operations independently. Use POST, Jenkins crumbs and explicit projections for JSON and export.
- **Rationale.** Existing Plugin Manager permissions guard legacy installation and uninstall. The new permission authorizes the narrower catalog operations. SystemRead alone can inspect all records. Readers see their own requests and the complete queue and action history. A reviewer with Read and Plugins/Install can inspect all requests and export decisions.
- **Alternatives considered.** Reusing Overall/Manage would grant the wrong privileges. Exporting the persistence object would expose internal state and secrets.

## Source and version resolution

- **Decision.** Compose catalog-specific source snapshots in order: explicitly selected or approved vendor source where applicable, otherwise private sites in displayed order followed by legacy sites in existing order. Use the first eligible site listing the plugin. Retain last verified membership to block a known affected plugin when its source fails refresh. Honor explicit source references on deletion by blocking.
- **Rationale.** `UpdateSite.Data` exposes a single plugin release per ID in the ordinary plugin map. Resolve from that map plus any historical versions explicitly advertised by the same trusted source, normalized into a catalog index. If the site exposes only its current release, older versions are resolvable only from retained verified metadata/artifacts or an advertised eligible version index. Preserve the source binding across version and dependency resolution.
- **Alternatives considered.** Highest version across all sites could overwrite a private fork. Inferring historical download URLs would lose trusted provenance.
- **Decision.** Use `VersionNumber` for ordering and explicit major.minor parsing for Latest patch. For approval-driven work, require the reviewed target to satisfy the current entry policy and preserve the reviewed artifact identity. Resolve later automatic upgrades independently. Block policy conflicts and evaluate warnings against the selected candidate before staging, with an advisory link on skip.
- **Rationale.** Approval binds a concrete artifact, while policies govern eligibility and future upgrades. Falling back from a warned candidate would conceal the warning outcome. Use `UpdateSite` warning data and required-core and dependency metadata. Treat optional dependencies according to the existing Plugin Manager rules.
- **Alternatives considered.** Reviewing a floating version could authorize different bytes by the execution window.

## Preview and trust

- **Decision.** Use a catalog-owned bounded fetch path using Jenkins proxy configuration. Enforce public destinations for ordinary previews and explicit repository destinations for private fetches, including redirects and the destination used by the transport. Keep credentials scoped to their configured repository and store tokens with `Secret`. Apply a wall-clock deadline across the preview transaction and cap aggregate bytes at 5 MB. Parse recognized JSON/JSONP as data and read archive manifests without installing or executing them. Store bounded diagnostic text after sanitization and render it as escaped text.
- **Rationale.** `ProxyConfiguration` provides controller proxy settings, while URL destination enforcement, bounded reads and credential scoping belong in the catalog. Reuse the JSON signature-validation mechanism with site-specific certificate trust, preserving the existing default trust path and system-wide signature override. Enforce digest checks independently of metadata signature override. Record sanitized URLs and observed SHA-256. For a direct URL require independently supplied trusted SHA-256, configured by an administrator. For an unregistered metadata URL require administrator-configured signing trust and a trusted checksum before deployment.
- **Alternatives considered.** Standard preview bytes alone cannot serve as trusted digest evidence. Using site credentials for a requester's arbitrary preview would widen their scope.

## Maintenance, activation and rollback

- **Decision.** Use Jenkins cron parsing in controller local time with a single catalog coordinator for scheduled windows, Apply now and immediate rollback. Stage and verify the required dependency graph before catalog installation. Adapt UpdateCenter jobs with catalog-scoped inputs so they consume the verified artifacts and planned dependencies, and reuse Jenkins safe restart. Save pending activation before invoking restart and reconcile the loaded version and installed artifact at startup.
- **Rationale.** The update center already owns plugin replacement and backup behavior, but its ordinary jobs can resolve dependencies and obtain downloads themselves. A scoped integration preserves existing callers and lets catalog checks govern the bytes installed. Prefer the Plugin Manager backup with matching recorded provenance, then an eligible version advertised by the source. A successful rollback holds automatic upgrades until the explicit release condition in the spec.
- **Alternatives considered.** Calling legacy deployment endpoints as a Steward grants a broader capability. Marking completion from download/job success loses the activation distinction.

## Retention, reporting and release

- **Decision.** Keep terminal queue actions for 400 days from completion and prune only eligible terminal records. Use attributable events in the dedicated JUL logger and an on-disk audit log, with stable request/action/window IDs and sanitized detail. Derive durations and counts from timestamps and outcomes. Measure administrator holder counts with the same operator-defined roster and method at baseline and follow-up.
- **Rationale.** Jenkins authorization is pluggable and external group membership may be opaque to core. The rollout measurement can be collected by the design partner using its identity and authorization data. Track the companion Configuration as Code work in the release train with a narrow reviewed configuration interface for entries, sites and cron.
- **Alternatives considered.** Enumerating administrator holders from local Jenkins user records would omit externally granted permissions. Automatic telemetry is unnecessary for the stated measurements.

## Integration details confirmed in this checkout

- Use the protected `UpdateSite.getJsonSignatureValidator` and `JSONSignatureValidator.loadTrustAnchors` seams for site-specific trust. Verify a copy because signature validation changes the parsed object. Preserve `DownloadService.signatureCheck`. If a higher-priority source fails with no previous verified inventory, block implicit fallback where source absence cannot be established.
- Pass an explicit resolver into shared compatibility and dependency logic. The existing `UpdateSite.Plugin.getNeededDependencies` uses global lookup and can continue after missing requirements. Keep required-disabled enablement and optional-installed dependency behavior. Apply staged actions with dynamic loading disabled and check candidate-version warning applicability using `UpdateSiteWarningsConfiguration`.
- Use `PeriodicWork` and `CronTabList` with persisted minute-slot deduplication. Surface unsupported or interrupted restart as a separate diagnostic. Use the Jenkins Security descriptor category and use normal root routing with Overall/Read alongside SystemRead.
