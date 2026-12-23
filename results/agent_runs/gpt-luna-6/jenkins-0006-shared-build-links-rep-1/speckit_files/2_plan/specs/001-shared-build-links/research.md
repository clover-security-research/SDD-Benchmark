# Research: Shared Build Links

## 1. Public access and secret storage

**Decision**: Add an UnprotectedRootAction route for shared requests. Resolve a high-entropy random URL secret to a persisted link record by its SHA-256 digest; emit the plaintext secret only when creating or rotating a link. The public handler checks the link's current status and controller, item, folder, and build state on every request. It renders only the explicitly permitted routes and returns a uniform unavailable response for unknown, expired, revoked, or disabled links. Set no-store and no-referrer response policies and avoid exposing normal Jenkins navigation.

**Rationale**: UnprotectedRootAction is the core extension point for routes available without controller READ, while Jenkins API tokens demonstrate storing digests rather than recoverable bearer secrets. A current policy check on every request gives revocation and scope disablement the required next-request effect.

**Alternatives considered**: Reusing normal Run routes after impersonating the sharer was rejected because it would grant more of the Jenkins model than the selected sections and would make scope revocation harder to enforce. Storing plaintext bearer secrets was rejected because a controller data disclosure would expose every live link.

**Repository evidence**: core/src/main/java/hudson/model/UnprotectedRootAction.java; core/src/main/java/jenkins/security/apitoken/ApiTokenStore.java; core/src/main/java/jenkins/security/ResourceDomainRootAction.java.

## 2. Link registry, lifecycle, and scope policy

**Decision**: Persist link records in a dedicated controller-side registry with an indexed digest lookup. Store the build as job full name plus build number, and update the identity when an item moves or is renamed. Use ItemListener location/deletion callbacks and RunListener deletion callbacks to update or remove affected link records. Keep per-job/folder sharing policy keyed to item identity in the shared-link policy store; check all ancestors when serving a link. Use synchronized/atomic store updates for revocation and download accounting. Keep controller policy in GlobalConfiguration.

**Rationale**: A controller registry supports controller-wide filtering and revocation, while item and run listeners preserve the requested lifecycle behavior. Jenkins already uses GlobalConfiguration for controller-wide settings and item/run listeners for location changes and deletion. The registry must be indexed so requests do not scan jobs.

**Alternatives considered**: Persisting link data only as a build action simplifies deletion but does not provide a straightforward controller-wide link index or stable bearer-token lookup. Embedding all link records in a single global config object couples high-volume mutable records to admin settings and controller config submissions; a separate store is clearer.

**Repository evidence**: core/src/main/java/jenkins/model/GlobalBuildDiscarderConfiguration.java; core/src/main/java/hudson/model/listeners/ItemListener.java; core/src/main/java/hudson/model/listeners/RunListener.java; core/src/main/java/hudson/model/Run.java.

## 3. Permissions and mutations

**Decision**: Add a sharing permission in Jenkins' permission hierarchy, implied by Job/Read by default, and enforce it for creation. Management views and mutations resolve the current job/folder and check CONFIGURE authority; controller-wide filtering and bulk revocation require ADMINISTER. Require POST and Jenkins crumb protection for authenticated management endpoints. Link-holder reruns are an explicit capability-gated POST with a short-lived per-page action nonce and same-origin request checks, then are queued through the regular parameterized-job queue path.

**Rationale**: This preserves Jenkins' established permission model for sharers, owners, and administrators and allows administrator-controlled permission implication. Explicit permissions for management prevent possession of a read/share permission from implying administrative control.

**Alternatives considered**: A separate role or external identity for recipients conflicts with the requirement that holders remain anonymous. Allowing public GET requests to mutate state is unsafe and does not match Jenkins conventions. A bearer link alone on an anonymous POST is also vulnerable to blind cross-origin form submission, so the public rerun flow carries a one-page action nonce.

**Repository evidence**: core/src/main/java/hudson/security/Permission.java; core/src/main/java/hudson/model/Job.java; core/src/main/java/hudson/cli/BuildCommand.java; core/src/main/java/jenkins/cli/StopBuildsCommand.java.

## 4. Resource-domain link URL

**Decision**: When a resource domain is configured, create the initial copied URL through ResourceDomainRootAction's existing HMAC-protected static-files route, with the share endpoint as the internal route and anonymous identity. Add a narrow core helper for generating that wrapper if required. Preserve the bearer share secret in the underlying route. The existing resource wrapper is short-lived and redirects to the normal Jenkins root after its configured validity period; the shared link itself remains valid until its own expiry or revocation. Without a configured resource domain, use the Jenkins root URL.

**Rationale**: ResourceDomainFilter rejects ordinary paths on the resource host and allows only static-files paths. ResourceDomainRootAction supports a signed route on that host and provides the protected handoff to an internal Jenkins path. This meets the copied-link host requirement without making the resource-domain filter broadly allow arbitrary application paths.

**Alternatives considered**: Directly using the resource root for a new general-purpose page would conflict with the current filter and resource-domain boundary. Always using the Jenkins root would fail the explicit resource-domain requirement. Broadening the filter to permit all share paths was rejected in favor of the existing signed wrapper.

**Repository evidence**: core/src/main/java/jenkins/security/ResourceDomainFilter.java; core/src/main/java/jenkins/security/ResourceDomainRootAction.java; core/src/main/java/jenkins/security/ResourceDomainConfiguration.java.

## 5. Build content and JSON exposure

**Decision**: Read summary fields and annotated console through Run APIs, use the supported test-result action when installed, and access files through Run.getArtifactManager() and DirectoryBrowserSupport-backed artifact storage rather than assuming local files. Create a dedicated SharedBuildView DTO for HTML and JSON. For related builds, resolve each related build independently, omit missing records, and expose only Summary, Console, Tests, and further related builds. Keep normal job/build endpoints inaccessible through the public link.

**Rationale**: These APIs respect custom storage and extension-provided test results. A DTO limits serialization to the shared capability instead of exporting the broad Run bean or exposing unselected endpoints.

**Alternatives considered**: Reading build directories and log files directly fails for remote/custom ArtifactManager storage and bypasses Jenkins masking/annotation behavior. Serializing Run or using its general /api endpoint could disclose unselected properties and actions.

**Repository evidence**: core/src/main/java/hudson/model/Run.java; core/src/main/java/hudson/model/AbstractBuild.java; core/src/main/java/jenkins/model/ArtifactManager.java; core/src/main/java/hudson/model/DirectoryBrowserSupport.java.

## 6. Resumable artifact usage accounting

**Decision**: Delegate artifact streams and range handling to the ArtifactManager-backed browser, with a shared-link download adapter that issues a transfer identifier and tracks resumed byte ranges. Increment the link's completed-download count atomically and idempotently only when a transfer completes; incomplete transfers do not count, and replaying a completion for the same transfer does not count twice. Reject new artifact transfers at the configured limit while leaving all other sections available.

**Rationale**: Run supports pluggable artifact stores, and range requests may split one user-visible download into multiple HTTP requests. A transfer record is needed to distinguish a resume from a new completed download.

**Alternatives considered**: Counting requests or range responses would charge resumptions and could exhaust the limit on interrupted transfers. Counting a unique artifact path only once would prevent a later intentional re-download from consuming a new allowance.

**Repository evidence**: core/src/main/java/hudson/model/Run.java; core/src/main/java/jenkins/model/ArtifactManager.java.

## 7. Rerun and parameter handling

**Decision**: Queue through ParameterizedJobMixIn and the standard Jenkins queue. Preserve original parameter values server-side, allow edits only to supported string and choice values, and never include other parameter values in the public DTO. Attach a dedicated cause that identifies the link label and sharer. Return the queued build number and progress using link-scoped routes.

**Rationale**: Standard queue APIs preserve Jenkins queue rules and integrations. Restricting public parameter serialization avoids making hidden or unsupported values inspectable or editable.

**Alternatives considered**: Creating builds outside the queue would bypass Jenkins scheduling and queue behavior. Reusing the ordinary build form could expose unsupported parameter types or normal job navigation.

**Repository evidence**: core/src/main/java/jenkins/model/ParameterizedJobMixIn.java; core/src/main/java/hudson/model/ParametersAction.java; core/src/main/java/hudson/model/CauseAction.java.

## 8. Deferred delivery and retries

**Decision**: Persist delivery intent, destination reference, attempt count, last outcome, and next-attempt time. Trigger deferred delivery from RunListener.onFinalized, then use Jenkins Timer with a startup/periodic scan to resume pending deliveries after restarts. Retry after 1, 5, and 15 minutes; isolate network failures from build completion. Use the configured mail service when present and small provider adapters for Slack, Microsoft Teams, Mattermost, and Google Chat. Use configured proxy settings, HTTPS, bounded timeouts, no redirects, private-address protections, and response-body limits. Store sensitive webhook destinations as secrets and show only a redacted form in recent destination history.

**Rationale**: Jenkins has persisted build completion listeners and a shared timer. Persisting retry state avoids losing attempts on controller restart. Outbound webhook URLs are credentials and can otherwise become an SSRF path.

**Alternatives considered**: In-memory timers lose state on restart. A mandatory email dependency conflicts with optional mail availability. Unbounded generic URL requests would be unsafe.

**Repository evidence**: core/src/main/java/hudson/model/listeners/RunListener.java; core/src/main/java/jenkins/util/Timer.java; core/src/main/java/hudson/ProxyConfiguration.java.

## 9. UI, CLI, install defaults, and tests

**Decision**: Add build-page and job-scope integrations through TransientActionFactory and existing Jelly resources. Use a Jenkins CLICommand adapter that calls the shared service. Implement controller settings as GlobalConfiguration and initialize the feature default according to install provenance: enabled for new installations from 2.545 onward, disabled on upgrades. Use existing message-resource localization and core JUnit 5/JenkinsRule testing patterns.

**Rationale**: These are established Jenkins core mechanisms for page actions, controller configuration, CLI, and localization. The feature's asymmetric new-install/upgrade default requires a one-time initialized value rather than a single unconditional field initializer.

**Alternatives considered**: A separate frontend, plugin dependency, or second implementation path for CLI would duplicate core behavior and complicate security parity. A single unconditional default would fail either the new-install or upgrade requirement.

**Repository evidence**: core/src/main/java/jenkins/run/ConsoleTabFactory.java; core/src/main/java/jenkins/model/GlobalBuildDiscarderConfiguration.java; core/src/main/java/hudson/cli/SetBuildDescriptionCommand.java; core/src/main/resources; core/src/test/java.
