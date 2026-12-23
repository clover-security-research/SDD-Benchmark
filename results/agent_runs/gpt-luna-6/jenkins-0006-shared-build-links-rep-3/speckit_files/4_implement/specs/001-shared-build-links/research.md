# Research: Shared Build Links

## Repository findings

- Jenkins is a Maven multi-module Java application. The feature's server-side home is `core`; core UI uses Stapler and Jelly under `core/src/main/resources`; the shared browser assets and Vitest tests live under `src/main` and `src/test/js`.
- Build page actions are commonly added with `TransientActionFactory<Run>` and `Tab` (for example `jenkins/run/OverviewTabFactory.java`). Persisted run-specific state can use `RunAction2`, but a global token index is necessary to resolve an opaque public token without enumerating builds.
- `UnprotectedRootAction` provides a route reachable without Jenkins controller `READ`; `jenkins.security.ResourceDomainRootAction` demonstrates token validation on an unprotected route. Existing `Run` console and artifact endpoints enforce normal permissions and are not public-share handlers.
- Jenkins uses `GlobalConfiguration` for controller settings, job properties for job-level configuration, `RunListener` for build lifecycle events, `ItemListener` for moves and deletions, and Jenkins XML persistence (`XmlFile`/`XStream2`) for controller-managed data.
- Test result actions are optional/plugin-provided; detect `AbstractTestResultAction` and expose Tests only when results exist and the feature is enabled.
- Jenkins core does not include the folders plugin's folder-property implementation. Folder disablement therefore needs a core extension contract consumed by folder implementations, rather than a hard compile-time dependency.

## Decisions

### 1. Implement as a Jenkins core capability

**Decision**: Keep all server-side functionality in `core`; add no runtime dependency. Use a transient run action for the share affordance and an authenticated run-scoped endpoint for management and release automation.

**Rationale**: Feature defaults and controller-wide behavior are part of the Jenkins product, while core already owns the build, queue, permission, and result abstractions. This follows the extension pattern used by the current build page.

**Alternatives considered**: A standalone plugin would allow independent release but cannot provide new-install defaults as part of the target Jenkins release without plugin installation. Adding code to `war` would bypass the core APIs and extension conventions.

### 2. Resolve bearer links through an isolated public action

**Decision**: Add an `UnprotectedRootAction` with a single shared-link route family. Generate an unpredictable token using a cryptographic random source; index by a cryptographic hash and persist only the hash for lookup. Keep an encrypted token copy only where required for deferred delivery/retry. Do not impersonate the creator and do not call the ordinary `Run` HTTP endpoints from holder routes. Each request checks current link and sharing policy before selecting only the requested, granted content. Unknown, expired, revoked, deleted-build, or disabled links receive the same unavailable status and body.

**Rationale**: `UnprotectedRootAction` supports access without controller `READ`, while isolating that access from Jenkins' ambient anonymous authorization. Per-request checks make revocation and policy disablement effective on the next request. Hash-only lookup limits exposure if registry storage is read; encrypted delivery material permits delayed notifications without keeping a plaintext bearer secret.

**Alternatives considered**: A public job/build URL would expose normal controller routing and unrelated actions. Reusing `doConsoleText` or `doArtifact` would still apply ordinary ACL semantics and could expose broader interfaces. A creator-authenticated identity would fail the requirement that links survive creator removal.

### 3. Store one controller-level link registry with lifecycle events

**Decision**: Store link records in a dedicated controller-owned manager persisted below `JENKINS_HOME`; index token hashes for constant-time lookup and keep build identity, creator snapshot, grants, expiry, counters, and delivery state in each record. Associate builds using their stable externalizable identifier, update references on item location changes, and remove records on build/job deletion. Use synchronized/atomic updates for state transitions and counters, and define compaction for expired records and audit entries.

**Rationale**: The token is presented independently of the job URL, and management must query/revoke links controller-wide. A controller registry supports these operations without scanning every build. `Run.getExternalizableId()`, `ItemListener`, and `RunListener` provide native identity and cleanup hooks.

**Alternatives considered**: Storing each link only as a build action would require a global scan to resolve tokens and to list all links. Keeping only an in-memory index would lose links and retry state on restart. A third-party database dependency is not justified for this feature.

### 4. Separate controller settings from sharing records

**Decision**: Use `GlobalConfiguration` for feature enablement, max lifetime, disabled sections, rollout default/migration marker, webhook restrictions, and the configured public base address. Use a persisted job property for job disablement and a folder-policy extension contract for folder scope. Resolve effective policy from controller through containing folders to job for creation and every holder request.

**Rationale**: This matches Jenkins controller and job configuration patterns while keeping optional folder integrations decoupled from core.

**Alternatives considered**: Storing settings in each link would make current disablement/max-lifetime policy hard to enforce. Adding a direct folder-plugin dependency would not work for Jenkins installations without that plugin.

### 5. Stream each granted build resource through feature-specific handlers

**Decision**: Build a holder page from an explicit summary DTO and allowlisted section views. Read console data via the existing annotated/masked log facilities; implement plain-text download and five-second polling for running builds. Read archive entries from `ArtifactManager`/`VirtualFile`, validate normalized relative paths, honor byte ranges and safe `Content-Disposition`, and count a download only when the transfer is complete (with continuation requests associated with the same transfer). Render test results through the available test-result action APIs. Recompute related builds from current upstream/downstream relationships; related pages inherit Summary and selected Console/Tests only.

**Rationale**: Jenkins already owns build storage and adapters; the feature can reuse safe data APIs without exposing the broader ACL-protected route surface. Explicit DTOs prevent selected sections from accidentally broadening into full model serialization.

**Alternatives considered**: Directly proxying ordinary build routes can disclose adjacent actions and does not satisfy a narrow token grant. Copying artifacts or logs into a second store creates duplicate retention and masking problems.

### 6. Queue reruns through the normal queue API with filtered parameters

**Decision**: Use `ParameterizedJobMixIn.scheduleBuild2` after checking the link's Re-run grant, current controller/scope policy, and job buildability. Construct the queued parameters from the original build; accept edits only for string and choice definitions, retain original values for other supported definitions, and add a cause that records the originating share link and creator snapshot. Return an opaque rerun tracking reference to the holder and expose progress only through that same link.

**Rationale**: This uses Jenkins queue and parameter semantics while avoiding the ordinary anonymous `doBuildWithParameters` permission path. Explicit filtering prevents a holder from changing credentials, file parameters, or other parameter types.

**Alternatives considered**: Calling the public build endpoint bypasses the feature's narrow parameter policy. Reconstructing queue internals directly would duplicate Jenkins scheduling logic.

### 7. Persist asynchronous delivery and audit state

**Decision**: Send email through configured Jenkins mail support and send chat notifications through a constrained webhook client. Persist delivery status, attempts, next attempt time, and response summary; use `RunListener` to start delivery on completion or abort and a timer/periodic worker to resume retries after restart at 1, 5, and 15 minutes. Record creation, extension, revocation, delivery, view, and completed-download audit/count events in the manager. Webhook targets reject unsafe URL schemes, credentials, redirects, and disallowed local destinations; administrators can define permitted destination policy.

**Rationale**: Delayed completion and retry must survive controller restart. Jenkins has a configured mail service and standard lifecycle/background-work extension points, but no general core audit store for this per-link history. A bounded manager log makes link-level events reviewable.

**Alternatives considered**: In-memory delayed tasks are lost on restart. Reporting success before the destination responds contradicts the spec. Unrestricted webhook fetching creates an unsafe server-side request path.

### 8. Make rollout defaults an explicit persisted migration

**Decision**: Store whether the administrator has saved a feature setting and distinguish first-time installation from upgrade at first initialization. Default sharing on for new installations at the target release and off for upgrades; after initialization, preserve the saved choice. Store maximum lifetime with a 30-day default and validate administrator input to 1–180 days.

**Rationale**: A simple boolean default would not satisfy the distinct rollout behavior and could silently enable an upgraded controller.

**Alternatives considered**: Always defaulting on risks exposing builds on upgraded installations; always defaulting off fails the new-install requirement.

## Risks and mitigations

- Bearer tokens can appear in browser history, reverse-proxy logs, and copied URLs. Use high entropy, one-way lookup hashes, encrypted delivery-only storage, immediate revocation, `Referrer-Policy: no-referrer`, no third-party page assets, and `Cache-Control: no-store`; ensure application logs never emit tokens.
- Build descriptions, causes, test names, and artifact names are untrusted. Escape all rendered strings, restrict holder DTO fields, validate artifact paths, and set safe content disposition and content type.
- Download completion and HTTP Range retries can race. Track transfer identities and perform atomic completion accounting; verify behavior for multiple concurrent downloads and resumed ranges.
- XML persistence may become large with high link/audit volume. Set retention/compaction rules and keep lookup indexes derivable from persisted records; validate write behavior under concurrent view and download traffic.
- The core repository cannot itself persist folder properties without a folder integration. Keep the policy SPI small and document folder plugin adoption as an integration requirement.
- The configured public sharing address must be correct behind reverse proxies and must not be inferred from an untrusted Host header. Require administrator configuration and use Jenkins' configured root URL only as a validated default.
- Creator identity is retained only as a stable display/audit snapshot; do not dereference the account during holder requests.

