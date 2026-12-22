# Research: Plugin Catalog & Self-Service Plugin Requests

## Controller integration and storage

**Decision.** Add a Jenkins core extension under `jenkins.plugincatalog`, with a Stapler root action, Jelly views and a Security-category global configuration. Use Jenkins permissions, Java logging and versioned Jenkins-home XML committed with `XmlFile` atomic writes. Use the extension's configuration binding as the integration surface for the companion JCasC release.

**Rationale.** The existing `GlobalConfiguration`, `PluginManager`, and Update Center establish these patterns. A single committed state boundary covers approvals, admissions, queueing and audit records. Keep network and installation operations outside the state lock.

**Alternatives considered.** Separate plugin, embedded database, and independent XML writes per entity. The first two add dependencies, and the last makes approval recovery and deduplication harder.

## Candidate selection and approvals

**Decision.** Resolve an explicit version exactly. For implicit versions, choose the highest eligible version within policy from the winning site and its verified inventory. Use Jenkins `VersionNumber` ordering. Treat a recognized numeric major.minor prefix as the fixed patch line. Use immutable candidate revisions covering plugin, version, source, integrity evidence and required dependencies. Count each authenticated identity once per current revision. Recheck permissions on approval and on final admission, which atomically adds or reuses an entry and queues a uniquely keyed action.

**Rationale.** Jenkins version ordering covers non-semver releases. A revision captures the reviewed candidate and permits editorial edits without losing approvals. Existing entries retain their policy. A request outside existing policy remains pending with a visible reason so the candidate or policy can be corrected.

**Alternatives considered.** Recalculate the patch line after every upgrade, clear all decisions after every edit, or silently replace an explicitly requested version. These approaches change administrator intent or obscure the scope of approval.

## Site precedence, trust and previews

**Decision.** Build a catalog resolver over verified Update Center metadata. Reorder managed private sites separately, inserting them before the project site while maintaining the existing sites' relative order. Preserve a converted site's ID and installed plugins. Select the first site listing the ID before applying version filters, including for dependencies. A temporarily failed refresh blocks affected resolutions when precedence cannot be established from verified inventory. Treat signed metadata as evidence for the artifact digest. For direct archives, require the exact approved bytes plus independently trusted digest evidence under controller trust rules. Apply the installation-wide signature override at the existing metadata signature gate while retaining artifact integrity requirements.

**Rationale.** `UpdateSite.updateData` and its signature validator provide the verification boundary. The parser's current plugin mapping is keyed by ID, so only versions actually advertised by trusted inventory can be offered, plus eligible retained backups for rollback. Use a site-supplied signed version collection as an optional catalog metadata extension, verified with the same site trust. A site with only ordinary metadata contributes its single advertised version and reports when it has no eligible candidate. Document and validate the extension with the signed private-site fixtures. A preview can describe an archive even if evidence required for installation is absent.

**Alternatives considered.** Fall through to a lower-priority site when a selected version is missing, infer download URLs from version strings, or trust a digest obtained solely from the submitted archive. Each would weaken provenance.

**Decision.** Centralize catalog outbound requests through a controller-proxy-aware transport. Validate configured destinations on initial requests, redirects and connections, and require explicit administrator authorization for private destinations. Keep credentials bound to their configured site origin. Validate and bound redirects and stream reading with one wall-clock deadline and aggregate byte budget. Sanitize diagnostics and provenance before exposure. Store site secrets via Jenkins `Secret`, and protect sensitive vendor source locators as well.

**Rationale.** `ProxyConfiguration` supplies Jenkins proxy conventions. Catalog preview must enforce user-supplied URL policy throughout the fetch, including diagnostic paths. Bound archive inspection separately from network reads and only extract metadata.

**Alternatives considered.** Generic URL fetching with automatic redirects and browser-side inspection. Neither provides the required controller-side policy and proxy guarantees.

## Verified installation and lifecycle

**Decision.** Reuse Update Center job verification, staging and replacement. Introduce a catalog path that accepts a preflighted dependency plan and checks policy, compatibility, source, checksum and active warnings at the installation boundary. Match plugin and version against UpdateSiteWarningsConfiguration.getAllWarnings and Warning.isRelevantToVersion, independently of advisory UI dismissal. Verify backup manifests and compare digests to trusted installed provenance before restoration. Reuse Jenkins backup conventions and `Jenkins.safeRestart(String)`. Serialize scheduled runs, Apply now and immediate rollback. Persist intent and checkpoints before side effects and reconcile installed state and staged artifacts after interruption.

**Rationale.** `UpdateSite.Plugin.deploy` resolves dependencies recursively through existing lookup, so direct reuse of that orchestration would bypass catalog precedence and checks. `UpdateCenter.InstallationJob` already handles downloads and backups. `Jenkins.safeRestart` drives quiet-down and readiness asynchronously, so a restart request and observed controller startup are distinct outcomes.

**Alternatives considered.** Use raw archive copying, let ordinary deploy select dependencies, or report restart as complete as soon as scheduled. These lose verification, resolution or audit guarantees.

## Scheduling, retention and reporting

**Decision.** Reuse Jenkins cron parsing and controller-time-zone matching from the timer trigger patterns. Coalesce overlapping starts under one durable batch owner. Store timestamps as instants and render scheduled events with their controller zone. Prune completed queue rows after 400 days while keeping request approval and audit history independent. Derive rollout metrics on the design-partner controllers from lifecycle and audit timestamps plus administrator-provided counts of eligible Overall/Administer holders at baseline and follow-up.

**Rationale.** Jenkins security realms and authorization strategies vary in how effective grants can be enumerated, so partner counts must use each site's authoritative identity and authorization data. Local records can support measurements without a new telemetry service.

**Alternatives considered.** New scheduler dependency, implicit default schedule, global telemetry collector, and calculating admin counts by enumerating only users known to Jenkins. These add infrastructure or yield incomplete counts.
