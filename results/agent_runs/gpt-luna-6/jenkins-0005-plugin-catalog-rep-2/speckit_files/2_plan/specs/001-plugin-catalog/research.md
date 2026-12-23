# Research: Plugin Catalog and Self-Service Requests

## Repository Findings

- Jenkins core already owns plugin inventory and lifecycle in `core/src/main/java/hudson/PluginManager.java` and `PluginWrapper.java`. Update-site metadata, dependency resolution, security warnings, and deployment jobs are in `core/src/main/java/hudson/model/UpdateSite.java` and `UpdateCenter.java`.
- `UpdateSite.Plugin.deploy(...)` and downgrade deployment use existing `UpdateCenter` installation jobs, but their current web-facing authorization checks require `Jenkins.ADMINISTER`. The delegated catalog path therefore needs a separate, permission-checked internal entry point to those job primitives; existing administrator endpoints and checks must remain unchanged.
- Metadata and artifact connections already use the configured proxy (`UpdateSite.connect`, `ProxyConfiguration.open`). Update-site signatures are verified by `JSONSignatureValidator`; the Jenkins default site and mirrors use existing trusted keys. Private site metadata needs per-site certificate validation and must not change default-site trust.
- `Jenkins.safeRestart()` is the safe restart API. Update Center jobs already coordinate installation status and restart behavior. Catalog work should use those asynchronous jobs and preserve Jenkins' wait-for-running-builds behavior.
- Jenkins-scoped permissions are declared with `PermissionGroup` and `Permission`. A separate Plugins/Install permission can be added without implying or inheriting Overall/Manage. Stapler handlers use explicit server-side checks, `@RequirePOST`, and JSON responses; UI control visibility is not authorization.
- Controller settings conventionally use an `@Extension` `GlobalConfiguration` with `load()`/`save()`. JCasC is external to this checkout and discovers ordinary serializable configuration properties through stable `@Symbol` conventions. Access credentials should use `hudson.util.Secret` and write-only form handling.
- JCasC plugin configuration guidance: [developer requirements](https://github.com/jenkinsci/configuration-as-code-plugin/blob/master/docs/developer/requirements.md) and [plugin developer guide](https://github.com/jenkinsci/configuration-as-code-plugin/blob/master/docs/developer/plugins.md).
- Plugin Manager UI assets live in `core/src/main/resources/hudson/PluginManager/`, `src/main/js/`, and `src/main/scss/pages/`. Java tests are under `core/src/test/java`; JS tests use Vitest/jsdom under `src/test/js`. No centralized accessibility test tool was found.

## Decisions

### Reuse Jenkins plugin installation and update-site infrastructure

**Decision**: Resolve plugins to a concrete `UpdateSite.Plugin`, retain the selected source and artifact identity, then use `UpdateCenter` installation jobs for downloads, dependency installation, status, and restart coordination. Add a catalog-only authorized adapter for job creation instead of weakening existing `ADMINISTER` checks.

**Rationale**: This keeps existing plugin lifecycle, dependency, checksum, proxy, and safe restart behavior as the source of truth, while allowing the new permission to be narrowly scoped to catalog actions.

**Alternatives considered**: Implementing a catalog downloader or installer would duplicate security and lifecycle logic; changing existing deployment endpoints to accept Plugins/Install would expand permissions outside the catalog. Both alternatives are rejected.

### Persist settings separately from operational records

**Decision**: Store enabled state, catalog entries, maintenance schedule, and private-site configuration in a Jenkins `GlobalConfiguration`. Store request revisions, approvals, queue transitions, and audit records in a dedicated durable controller store under `JENKINS_HOME`, independently serialized and pruned by event/action timestamp only after 400 days. Save state transitions before scheduling background work.

**Rationale**: This matches core persistence conventions and keeps volatile worker state out of the source of truth. Separating operational records prevents declarative configuration reloads from replacing request and audit history. A persisted action state supports recovery after controller restarts.

**Alternatives considered**: Keeping all records in the global configuration would mix administrator-managed configuration with append-heavy user activity and make JCasC reload semantics ambiguous. Keeping history only in logs or Update Center's transient job list cannot satisfy queryable 400-day retention.

### Add an independent controller-scoped permission

**Decision**: Define `Plugins/Install` in a new Jenkins-scoped permission group with no implication from Overall/Manage. Check the relevant permission at each operation: Overall/Read or Overall/SystemRead for read-only views, Overall/Read for filing and own pending-request edits, Plugins/Install or Overall/Administer for approvals and catalog actions, and Overall/Administer for catalog policy, enablement, schedule, immediate apply, and global site ordering.

**Rationale**: This satisfies the least-privilege boundary and protects existing administrator workflows. Site ownership checks supplement, rather than replace, the install permission.

**Alternatives considered**: Reusing Overall/Manage would grant unrelated controller powers; relying on UI hiding would leave direct Stapler calls unprotected. Both conflict with the requirements.

### Keep approval records immutable across request edits

**Decision**: Give every request edit a monotonically increasing revision and append it to request history. Keep approvals and rejection/comment records immutable and visible. Only approvals attached to the current revision count toward the two-approver threshold; after an edit, the request remains pending until two distinct authorized users approve the current revision.

**Rationale**: Reviewers can see the full decision history while approvals cannot silently authorize materially changed plugin, version, source, or justification details.

**Alternatives considered**: Deleting old approvals would lose the required audit trail. Counting approvals for superseded details could authorize a changed request without two reviewers seeing those details.

### Resolve sources deterministically and bind actions to reviewed artifacts

**Decision**: Resolve configured private sites in their administrator-defined order, then inspect the existing Jenkins update-site list in its current order. Do not rewrite that list when the catalog is enabled. The first site listing the plugin wins for the plugin and its dependencies. Persist the approved source, version policy/requested version, artifact URL, and checksum with the action. Refresh metadata at maintenance time; if an approved fixed-version artifact is no longer available or its identity changed, fail/skip visibly instead of substituting another artifact. Policy-based Latest and Latest patch entries resolve to the current selected candidate at window execution.

**Rationale**: It gives private sources precedence over the public default, preserves existing custom site order, makes dependency source choice reproducible, and prevents a request approved for one artifact from installing a different one after metadata changes.

**Alternatives considered**: Mutating the controller's global update-site list would affect plugin management beyond the catalog. Resolving from whichever site responds first would make source selection nondeterministic. Replacing unavailable approved artifacts automatically would bypass review.

### Verify private sites with their registered certificate and encrypt tokens

**Decision**: Model each private source separately from the legacy update-site list and adapt the existing update-site parser/deployment path to validate its metadata signature against that site's registered certificate. Persist token values as `Secret`; render only whether a token is configured, and treat an empty edit value as keep-existing unless the owner/admin explicitly clears it. Use the default token parameter name `token`.

**Rationale**: This makes trust explicit per source without weakening Jenkins default-site signature behavior, while using native secret-at-rest handling.

**Alternatives considered**: Reusing default Jenkins roots for private metadata provides no site-specific ownership boundary. Plaintext tokens or returning decrypted values to forms expose credentials unnecessarily.

### Bound and constrain user-supplied source previews

**Decision**: Permit HTTP and HTTPS URLs for update-site documents or plugin archives, route requests through Jenkins proxy configuration, enforce a 20-second total deadline and 5 MB cumulative read cap, cap redirects and revalidate every redirect target, and reject loopback, link-local, and controller-local targets. For unrecognized responses, retain only the first 2 KB of body content with status and content type. Preserve recognized preview fields and approved source identity with the request.

**Rationale**: The preview is initiated by a user with read access but makes a controller-originated request. Bounds satisfy the acceptance criteria; target validation reduces server-side request forgery exposure without preventing registered private sites from being used as trusted catalog sources.

**Alternatives considered**: Unbounded redirects or reads can consume controller resources; unrestricted controller-local targets can expose internal services. Rejecting all private site registration would defeat the private-source use case, so private sources use the explicit registered and certificate-verified path.

### Persist schedule in controller local time and run asynchronously

**Decision**: Represent the maintenance schedule with Jenkins cron syntax evaluated in the controller's configured time zone. A Jenkins scheduled worker checks due work and submits a non-overlapping asynchronous maintenance run; manual apply uses the same service and is administrator-only. Persist queue state around job submission and resume/reconcile interrupted work after restart. Queue completion schedules `Jenkins.safeRestart()` only when the resulting plugin changes require restart.

**Rationale**: This follows Jenkins timer and async worker conventions, avoids blocking HTTP/timer threads, and matches the specification's controller-time-zone assumption. Reconciliation makes maintenance state durable across restarts.

**Alternatives considered**: An independent scheduler library or a blocking request handler would introduce unnecessary runtime dependencies or risk controller responsiveness. Per-schedule time zones are outside the specified v1 scope.

### Expose user actions as Stapler page/form contracts and exported JSON

**Decision**: Add a catalog page under the Plugin Manager, with Jelly templates and existing frontend patterns. Use POST-only Stapler handlers for state changes and `@ExportedBean`/`@Exported` (or the existing JSON response helpers) for read APIs and machine-readable queue/history export. Keep API data sanitized: no access tokens, and diagnostic URL response excerpts never exceed 2 KB.

**Rationale**: This fits core's current interaction and API conventions and meets the machine-readable queue requirement without adding a separate REST framework.

**Alternatives considered**: A separate web service/module is unsupported by this monorepo architecture; UI-only behavior would not meet the export requirement.

### Meet accessibility through native controls and explicit verification

**Decision**: Build on semantic Jelly forms and existing Plugin Manager patterns, keep all actions keyboard-operable with visible focus and labels, and include accessibility checks for each catalog view and modal/validation state. Since no repository-wide automated WCAG tool exists, combine DOM/browser assertions with manual keyboard and screen-reader checks during implementation.

**Rationale**: WCAG 2.1 AA is an explicit acceptance criterion, and frontend conventions are available, but no existing centralized accessibility automation can be assumed.

**Alternatives considered**: Assuming existing markup is accessible does not establish compliance; adding an unrelated third-party runtime dependency is unnecessary. An implementation-phase test dependency may be considered if core test infrastructure supports it.
