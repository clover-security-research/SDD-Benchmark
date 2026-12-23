# Research: Shared Build Links

## Jenkins architecture and extension points

**Decision**: Implement this as core Java functionality with Jenkins UI resources, rather than a separate service or plugin. Place domain services, actions, CLI commands, and listeners under a feature package in `core`; use existing frontend source only for client-side interactions.

**Rationale**: The checkout is a Maven multi-module Jenkins repository. `core/` owns `Run`, `Item`, `ArtifactManager`, Stapler actions, permissions, and lifecycle extension points. Core Jelly resources live in `core/src/main/resources`; browser source and tests live under `src/main` and `src/test/js`. Existing run actions include `jenkins/model/run/KeepRunAction.java`, while dynamic run actions are provided by `jenkins.model.TransientActionFactory`.

**Alternatives considered**: A standalone plugin would separate the feature from the controller-wide policy, admin UI, and core run lifecycle it must integrate with. A WAR-only implementation would not fit core extension and persistence conventions.

## Persistence and build identity

**Decision**: Use a central, indexed, durable registry under `JENKINS_HOME`, persisted with Jenkins `Saveable`/`XmlFile` conventions. Store a SHA-256 hash of a 256-bit random URL secret, plus link records, download sessions, and deferred-delivery state. Keep the secret out of ordinary build actions and API representations. Update stored job identity on item moves/renames and remove grants when a build or job is deleted.

**Rationale**: Links must be listed/revoked across builds, survive controller restarts and creator removal, and enforce a controller-wide maximum. Per-build storage alone makes administrator search and atomic download accounting difficult. Jenkins provides lifecycle callbacks (`RunListener`, `ItemListener`) and `XmlFile` persistence patterns. Job full names change on rename/move, so registry identity must be updated through those callbacks; build number remains the per-job build key.

**Alternatives considered**: Persisting a plaintext capability token exposes active bearer grants in controller storage and backups. Storing records only on individual builds complicates global listing and quota coordination. Deriving identity from a URL path would break on job rename/move.

## Permissions and holder access

**Decision**: Introduce a dedicated item-scoped share permission inheriting from `Item.READ` by default, following Jenkins `PermissionGroup`/`Permission` patterns. Use it for creation and sharer self-management; require `Item.CONFIGURE` for job/folder-wide management and `Jenkins.ADMINISTER` for global management. Serve holders through one narrow `UnprotectedRootAction` dispatcher. Validate the capability, link state, controller policy, and inherited item policy before each content or action request. Return the same unavailable result for unknown, expired, revoked, or disabled grants.

**Rationale**: `Item.READ` is the specification's default for Run/Share, while current Jenkins also has item `BUILD` and run-level `ARTIFACTS` permissions. The holder route must grant anonymous access only within a capability, never fall through to normal `Run` URL dispatch. `jenkins/security/ResourceDomainRootAction.java` and `ResourceDomainConfiguration.java` are local examples for unprotected routes and resource-root handling; the feature still needs its own grant validation.

**Alternatives considered**: Using `Item.BUILD` as the share permission would inherit a permission unrelated to read-only sharing and make restriction harder to communicate. Dispatching anonymous requests into ordinary build URLs risks exposing unselected actions and controller navigation. Authentication as anonymous without capability validation would expose content under existing authorization rules, not the selected grant.

## Section data and resource serving

**Decision**: Resolve build data using Jenkins APIs at request time. Use `Run` summary/causes, console log APIs and annotations, test-result actions where installed, `Run.getArtifactManager()` and `VirtualFile`, and upstream/downstream relationship APIs. Let `ArtifactManager` own storage access; do not assume local files. Resolve related builds dynamically and skip deleted/unavailable entries. Keep related-build pages limited to Summary plus the original link's Console/Tests; do not include Artifacts or Re-run.

**Rationale**: Builds may still be running when shared, and selected sections can become available later. The repository supports pluggable artifact storage; `DirectoryBrowserSupport` and `Run.doArtifact` show existing safe streaming patterns. `AbstractBuild` relationship APIs and `Run` causes provide the existing relationship model.

**Alternatives considered**: Snapshotting section content at link creation would omit results and artifacts produced later. Reading artifacts directly from build directories would break external artifact managers. Copying all related-build data into each link would be stale and duplicate controller data.

## Resumable download allowance

**Decision**: Track per-link/per-artifact download sessions. Reserve an allowance atomically before streaming to prevent concurrent requests exceeding the configured cap. Use an HttpOnly, SameSite session cookie to associate resumed `Range` requests with the same attempt. Mark one allowance consumed only after the response stream completes; release incomplete sessions after 24 hours. Keep completed-download usage separate from active reservations in the UI.

**Rationale**: The specification requires interrupted/resumed transfers to count once and concurrent downloads not to overrun a limit. A persisted server-side session is needed to distinguish a resumed transfer from a new download. A 24-hour abandoned-session timeout is a bounded implementation assumption where the spec does not define a resume window.

**Alternatives considered**: Counting every HTTP request would charge range retries multiple times. Counting at response start would charge interrupted downloads. Counting only completed files without reservations would let concurrent requests exceed the allowance.

## Controller and item policy defaults

**Decision**: Persist a one-time install-kind marker when initializing controller settings. Seed sharing disabled for an existing/upgraded home and enabled for a new installation; do not infer the default solely from the absence of a feature-specific XML file. Persist job/folder policy and compute the effective value through all ancestors on each holder request. A later policy re-enable restores links unless individually expired or revoked. When a kept-forever build is unmarked through `Run.keepLog(false)`, assign its non-expiring links the current maximum lifetime starting at the unmark time.

**Rationale**: One boolean default cannot express the different new-install and upgrade behaviors required by FR-027. Jenkins exposes install and upgrade lifecycle state, but initialization timing must be verified during implementation so the decision is made exactly once and remains stable after restart. `Run.keepLog(boolean)` is the existing mutation point for the keep-forever lifecycle and can notify the registry when a build is unmarked.

**Alternatives considered**: Defaulting all homes off violates new-install behavior; defaulting all homes on violates the upgraded-install rollout requirement. Rewriting or revoking every link when policy is disabled violates the specified suspend-and-restore behavior.

## REST, CLI, and JSON representation

**Decision**: Provide JSON REST operations and a `CLICommand` that call the same share service. Define the initial REST surface and CLI flags in [contracts/shared-build-links-rest.md](contracts/shared-build-links-rest.md) and [contracts/shared-build-links-cli.md](contracts/shared-build-links-cli.md). Require authenticated item permission checks for automation, POST for mutations, and return the created URL directly. Holder JSON is the machine-readable form of the same included sections and summary as the HTML page.

**Rationale**: Jenkins core uses Stapler actions and `@RequirePOST` for HTTP mutations and `CLICommand` subclasses for command-line operations. Sharing code paths avoids drift between the UI, API, and CLI. REST paths and JSON schema are not specified in the product specification, so the contracts record explicit design choices.

**Alternatives considered**: Separate UI/API/CLI implementations risk differing permission checks or accepted options. Reusing Jenkins' broad generic build API does not create a scoped grant or satisfy the explicit link response contract.

## Delivery and retries

**Decision**: Use an email adapter only when the Mailer plugin is installed and configured, and HTTP webhook adapters for the four named providers. Persist destination, delivery type, status, response summary, attempt count, and next-attempt time. Trigger deferred delivery from `RunListener` on completion or abort and schedule durable retry state at 1, 5, and 15 minutes through Jenkins' `Timer` infrastructure. Delivery failure remains independent of link validity.

**Rationale**: Jenkins core does not bundle the Mailer API as a required dependency; its existing code checks Mailer reflectively. Run lifecycle and timer extension points already exist. A user-controlled webhook destination is an outbound request surface, so apply destination validation and Jenkins proxy/network configuration.

**Alternatives considered**: A mandatory mail dependency would break installations without Mailer. In-memory retry tasks would be lost on restart. Coupling delivery success to link creation would contradict the requirement that a webhook error does not invalidate the link.

## Settings migration and localization

**Decision**: Follow `GlobalConfiguration` for controller settings and existing item configuration/property patterns for job/folder settings. Use Jenkins localizer resource bundles and standard Jenkins style for holder pages. Use English, Brazilian Portuguese, French, German, Italian, Japanese, Russian, and Traditional Chinese for the initial eight locales.

**Rationale**: These are the repository's established settings and localization mechanisms. The specification requires eight locales but does not name them; the selected set is a reasonable first release choice and matches existing localized resources in `core/src/main/resources`.

**Alternatives considered**: A separate settings database would be inconsistent with Jenkins configuration. A custom header/theme requirement is explicitly out of scope. Shipping only English or delaying locale selection would not meet FR-032.

## Security response behavior

**Decision**: Use `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex`, and a restrictive page resource policy for holder responses. Avoid exposing bearer tokens to navigation, external resources, telemetry, and returned JSON except the link itself at creation. Ensure mutations use Jenkins CSRF protections and validate webhook schemes/hosts before outbound calls.

**Rationale**: The URL is a bearer credential and holder pages contain private build data. Jenkins' resource-root support helps isolate resource requests, but does not replace authorization at the share route. Webhook destinations can otherwise turn an authenticated action into an unintended server-side request.

**Alternatives considered**: Default browser caching and referrer behavior can retain or disclose capability URLs. Reusing standard Jenkins navigation can let a holder discover unrelated controller content.
