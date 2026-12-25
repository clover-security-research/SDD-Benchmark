# Research decisions for the plugin catalog

## Site priority and available releases

**Decision.** Build an ordered catalog view over managed private sites followed by the existing UpdateCenter sites in their saved relative order. An administrator can explicitly adopt an existing site by stable ID and move it into the managed list. Bind the selected origin and release to the action. For unbound selections, stop at the first site listing the ID even if its candidates fail policy. Repeat that selection independently for each required dependency.

**Rationale.** In `core/src/main/java/hudson/model/UpdateSite.java`, Data maps each ID to one Plugin. Treat standard metadata as a singleton candidate set. For repositories publishing multiple releases, support an optional signed top-level `catalogVersions` object in the same update-site document, keyed by plugin ID, with arrays of ordinary release records carrying version, URL, requiredCore, dependencies, size and checksums. Merge the primary record with these records only after verification. Conflicting records for an ID/version invalidate that candidate. Compare releases with Jenkins VersionNumber, extracting the leading numeric major.minor pair separately for patch tracking. Anchor an unrecognisable patch line to the exact approved version.

**Alternatives considered.** UpdateCenter.getPlugin(id, minimumVersion) can fall through to a lower-priority provider. Synthesizing historical download URLs cannot prove current availability, provenance or checksums. Global reordering would affect the existing Plugin Manager.

## Trust and network access

**Decision.** Reuse UpdateSite's signature validation seam and the existing JSONSignatureValidator for private signed metadata, scoping the verification certificate to that managed site. Support the registered signing leaf by checking the actual signing certificate against it and validating signature and certificate validity using established verification code. Keep existing project site and mirror verification and the administrator's noSignatureCheck semantics. Connection testing explicitly reports verified, failed or unchecked plus count when available. Treat submitted update-site JSON as metadata requiring a recognized trust source for signed-site execution. Direct archives use a complete reviewed SHA-256 fingerprint.

**Rationale.** UpdateSite.updateData verifies before caching. Its verification errors can include the configured URL. Store a credential-free canonical URL and a separate hudson.util.Secret, adding the token only at transport time for the repository's registered scope. Use ProxyConfiguration.newHttpClientBuilder and newHttpRequestBuilder for all catalog reads with automatic redirects disabled. Validate each HTTP(S) destination against controller network policy, including address resolution and redirect hops, apply an overall deadline and never forward tokens outside their repository scope. Explicitly registered private destinations can use administratively permitted internal networks. Make transport errors, audit records, status objects and parser diagnostics pass through one secret-safe projection before logging or rendering.

**Alternatives considered.** Global trust-store changes would extend a private site's authority to other sites. DownloadService.loadJSON assumes a metadata shape and does not implement the preview limits. Generic redirect handling cannot enforce per-hop credential scope.

## Preview and review

**Decision.** Stream into a bounded temporary file with at most 5 MB read across the operation and a single cancellable 20-second wall-clock deadline through parsing. Treat unconfirmed completeness at the cap as ineligible. Classify by content, handle plain JSON and Jenkins callback-wrapped JSON as data, inspect archive manifests with bounded decompression, and compute the archive digest over all bytes. Keep at most the first 2 KB of redacted inert diagnostic text, with status and content type. Release temporary files on failure or cancellation.

**Rationale.** A preview qualifies an exact plugin and version. A signed site document can describe several plugins, so require a single explicit selection. A direct archive has no independent metadata checksum, making a complete digest and manifest essential to reproduce the reviewed artifact.

**Alternatives considered.** Extension-only classification mishandles landing pages. Partial content cannot establish a digest. Evaluating a JavaScript wrapper is unnecessary.

## Window execution, advisories and recovery

**Decision.** Refresh every configured site's metadata into a per-window snapshot with explicit freshness, trust and warning availability. Compare warnings from current applicable trusted feeds (including project advisories for private forks and direct sources) by plugin ID and Warning.isRelevantToVersion against every proposed version. Reject unavailable authoritative warning information and distinguish a valid empty feed. Preflight the complete required dependency graph, exact versions, core constraints and advisories before applying any member. Stage downloads and verify actual ID, version and checksum against the approved records, including cached files. Then install dependencies in topological order, recording shared dependency outcomes once. Reject cycles and incompatible version constraints. Recheck eligibility immediately before mutation. A saved backup must identify its version and match its recorded digest and the same eligibility checks.

**Rationale.** UpdateSite.Plugin.deploy recursively obtains getNeededDependencies through ordinary UpdateCenter lookup. Add an internal exact-artifact path to the existing installation machinery to avoid that second resolution. UpdateCenter.InstallationJob and DownloadJob already handle checksum validation, replacement with a .bak copy and optional dynamic loading. Retain these behaviors and feed credential-free source identifiers to job status. Serialize catalog mutations affecting the same installed archive and coordinate with existing update jobs. Record outcomes independently and call Jenkins.safeRestart once after a changed batch, after persisting restart intent. On startup reconcile interrupted actions against actual plugin identity/digest before claiming further work. An immediate rollback uses this same path for the requested plugin and its dependencies only.

**Alternatives considered.** The installed-plugin warning monitor evaluates a different version from the pending action. Ordinary downgrade jobs cannot enforce the entire preflight. A forced restart would interrupt builds. The rollout's 15-minute target includes build drain and must be measured on real controllers.

## Durable decisions and window recovery

**Decision.** Keep request revisions, account-keyed reviews, entry generations, durable action IDs, window claims and audit event IDs in one controller-owned XML snapshot. Serialize short mutations under a controller-local lock. Build a prospective snapshot, commit with XmlFile, then publish the snapshot and acknowledge the request. The second distinct approval, policy decision and linked queue row share one commit. Key window claims by scheduled occurrence and action ID. Run downloads outside the lock and check the claim, current enablement and entry generation again at the installation boundary. Keep authorization and network I/O outside long critical sections while rechecking mutable authorization at commit.

**Rationale.** core/src/main/java/hudson/XmlFile.java uses AtomicFileWriter. core/src/main/java/hudson/model/UpdateCenter.java maintains live jobs and persists a subset of installation status via InstallUtil. Catalog history needs stable identities across requests, windows and restarts. Persist the intended artifact identity and checksum before file replacement. On boot, compare installed or staged bytes with the recorded target, reconcile partial dependency changes and finish the pending safe restart or mark the action interrupted for explicit retry when evidence is ambiguous. Record restart completion only after the controller has returned and verified the installed versions. Keep the request's outcome summary after 400-day action cleanup. Emit the named audit log from committed events using stable IDs for reconciliation.

**Alternatives considered.** Independent descriptor saves leave a crash interval between approval and queue creation. An in-memory executor lock alone drops claims at restart. Replaying every running job could reinstall a completed artifact. Retain existing Update Center jobs as deployment primitives and Jenkins.safeRestart(String) as the build-draining mechanism.

## Delegate catalog operations in core

**Decision.** Add an extension implementing `hudson.model.RootAction` at `plugin-catalog`. A `ManagementLink` in `Category.SECURITY` links to enablement and scheduling. Define a dedicated localized `PermissionGroup` with `Install` scoped to `PermissionScope.JENKINS`, implied by `Jenkins.ADMINISTER`. Use Stapler POST handlers, Jenkins crumb protection, explicit server-side role and ownership checks, and typed read-only DTOs for the queue's `Api`. Read and SystemRead can inspect pages, including a read-only management view. Overall/Read permits filing and pending edits by the requester. Steward mutations recheck enabled state, site ownership and the requested operation. Manage alone grants no Steward operations.

**Rationale.** Existing `core/src/main/java/hudson/PluginManager.java` requires SystemRead for parts of its UI and Administer for existing mutable operations. A separate root supports Overall/Read and isolates catalog-scoped delegation. `core/src/main/java/hudson/model/ManagementLink.java` provides the Security category. Use Jelly and localized resources following `core/src/main/resources/hudson/PluginManager/`. Provide keyboard-accessible reorder controls, semantic labels and tables, visible focus and textual statuses. Ship role guides and Artifactory/Nexus repository examples alongside core catalog help resources.

**Alternatives considered.** Reviving the deprecated UploadPlugins and ConfigureUpdateCenter permissions would grant different capabilities. A freestanding frontend would duplicate Plugin Manager conventions and require another build surface.

## Validate using the Maven reactor

**Decision.** Use the Java 21 baseline, JDK 21 or 25 and Maven 3.9.6+ from `CONTRIBUTING.md`. Use JUnit Jupiter in `core/src/test/java` for pure policy and state rules, and the Jenkins harness in `test/src/test/java` with WebClient, a dummy realm, MockAuthorizationStrategy, signed local fixtures and restart-capable sessions for HTTP, permission, restart and persistence assertions. Build a WAR with `mvn -am -pl war,bom -Pquick-build clean install` and launch via `mvn -pl war hpi:run` for manual accessibility and delegation validation.

**Rationale.** `test/src/test/java/hudson/PluginManagerTest.java` demonstrates the fixture and authorization APIs and compares real HTTP JSON output. Use normal reactor test goals without quick-build for tests because that profile skips even test compilation.

**Alternatives considered.** Live update sites cannot reproduce precedence, timed-out previews or deterministic warning changes. A simulated controller alone cannot prove the Stapler permissions or persistence across restart.
