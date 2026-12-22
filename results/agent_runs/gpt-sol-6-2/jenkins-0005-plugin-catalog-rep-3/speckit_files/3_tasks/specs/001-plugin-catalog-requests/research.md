# Technical research

## Controller integration

**Decision** — Add a Jenkins core extension under `jenkins.plugincatalog`, with a Stapler root action, localized Jelly views and a Security global configuration descriptor. Define Plugins/Install in its own permission group with administrator implication. Check effective permissions and ownership on every route, including exports and API projections.

**Rationale** — Existing GlobalConfiguration descriptors, Plugin Manager views and Jenkins ACLs provide the configuration, presentation and authorization conventions. Optional SystemRead follows the controller's existing permission enablement.

**Alternatives considered** — A separate plugin would add a deployment dependency to first enablement. Extending Plugin Manager authorization would broaden delegation beyond catalog operations.

## Persistence and ownership

**Decision** — Persist versioned feature state with XmlFile atomic replacement under JENKINS_HOME and synchronize transactions on the controller. Use Jenkins Secret for site tokens, a durable outbox for audit delivery, and disk-backed verified staging and backups.

**Rationale** — A single commit can cover approval, entry creation, queue insertion and audit intent. Outbox event IDs support deduplication across interrupted delivery. Catalog and queue IDs remain stable across controller restarts.

**Alternatives considered** — Independent XML files make cross-record approval recovery harder. An external database adds a runtime dependency.

## Transport and trust

**Decision** — Use ProxyConfiguration's HTTP builder with explicit redirect handling, HTTPS vendor destinations governed by an administrator-controlled preview allowlist, and destination checks on every hop. Use an empty allowlist by default. Validate registered private metadata with JSONSignatureValidator and the registered PEM trust anchor. Delegate default site trust to existing UpdateSite behavior. Keep credentialed artifact delivery on explicitly authorized destinations, defaulting to the metadata origin.

**Rationale** — Explicit routing preserves controller proxy support and enforces destination and credential boundaries. Apply one wall-clock deadline and one body budget to preview, including redirects, parsing and archive inspection. For an archive that cannot be fully verified within the budget, record an actionable preview error and require a supported verifiable source. Store diagnostics through a shared redaction and plain-text rendering path.

**Alternatives considered** — Automatic redirects conceal hop decisions. Full downloads during preview exceed the required bounds. Global registration of vendor URLs would change ordinary dependency resolution.

## Version sources and precedence

**Decision** — Adapt the UpdateSite current-release model to a catalog-owned version index. Consume Jenkins historical version metadata for project releases and define a signed companion version index for private feeds that publish history. Treat a standard single-version private feed as a valid singleton. Use VersionNumber ordering and a numeric major/minor prefix for patch matching. Evaluate private sites in displayed order followed by the existing sites in their relative order, and reserve each plugin ID to the first site that advertises it even if none of its releases qualifies.

**Rationale** — Standard metadata supplies one release per ID. Historical selection requires explicit version, checksum and compatibility records. A reviewed explicit URL retains its source binding, and registered-site discovery uses ordinary precedence. A failed higher-priority refresh must not silently transfer ownership to a lower-priority feed.

**Alternatives considered** — Guessing archive URLs provides insufficient provenance. Merging candidates across sites defeats source precedence.

## Apply, restart and rollout

**Decision** — Resolve and validate each root with its complete required dependency closure, stage verified artifacts, serialize commits with Plugin Manager operations, and persist the expected on-disk and active versions before requesting Jenkins safe restart. Submit catalog commit batches on the existing UpdateCenter installer executor through a narrow internal seam. Reuse archive and checksum mechanics without invoking UpdateSite.Plugin.deploy, which performs its own dependency resolution. Apply UpdateSiteWarningsConfiguration warning relevance and ignore semantics to proposed versions and merge trusted private-site warnings. Use CronTabList with the controller time zone and a controller-owned single-run guard through startup reconciliation. Maintain rollback eligibility and automatic-upgrade suppression in catalog state. Expose management configuration for coordination with Configuration as Code and use local audit-derived rollout measurements.

**Rationale** — A configuration change, install failure or restart can occur between a download and activation. Durable run state and backup evidence support reconciliation. Test dependency resolution and authorization with synthetic local fixtures and verify restart behavior in a packaged controller.

**Alternatives considered** — Dynamic loading conflicts with the maintenance workflow. An independent restart implementation would duplicate queue/build draining. Remote telemetry introduces a separate data path without a feature requirement.
