# Research: Inbound Webhook Triggers

## Repository Findings

### Per-job configuration and UI

- **Decision**: Store hook settings in a core `OptionalJobProperty<Job<?, ?>>` and contribute a job action for Webhooks and Deliveries.
- **Rationale**: `hudson.model.JobProperty` is explicitly persisted with job configuration, rendered through `config.jelly`, and can contribute actions with `getJobActions`. `JobPropertyDescriptor.isApplicable(Class)` provides the applicability control. This covers built-in job types and the normal config.xml round-trip.
- **Alternatives considered**: Store all hooks in a controller-wide configuration; rejected because settings are job-owned, job export/restore must include them, and job ACLs govern management. Use a plugin-specific trigger on individual job types; rejected because the feature must be available across buildable job types without a provider plugin.
- **Evidence**: `core/src/main/java/hudson/model/JobProperty.java`, `core/src/main/java/jenkins/model/OptionalJobProperty.java`, `core/src/main/java/hudson/model/Job.java`.

### Public ingress and permission model

- **Decision**: Use a narrow `UnprotectedRootAction` ingress route keyed by an opaque hook ID; authenticate with the configured provider secret before parsing/scheduling. Register a path-limited `CrumbExclusion` only for this ingress route. Use a separate job action with explicit `Item.READ` or `Item.CONFIGURE` checks for management and history.
- **Rationale**: Jenkins has explicit `RootAction` and `UnprotectedRootAction` extension points. Provider callbacks cannot use Jenkins browser sessions or crumbs, so the intentionally public ingress surface is limited to one route protected by HMAC/token validation. The narrow crumb exclusion avoids turning off CSRF protections for authenticated UI/API mutations, which remain under item ACL checks and normal POST/crumb handling.
- **Alternatives considered**: Route webhooks through job configuration/action endpoints; rejected because those routes normally rely on authenticated Stapler item access and expose job paths. Use an unauthenticated global route without a credential check; rejected because it would permit arbitrary build scheduling.
- **Evidence**: `core/src/main/java/hudson/model/RootAction.java`, `core/src/main/java/hudson/model/UnprotectedRootAction.java`, `core/src/main/java/jenkins/security/csp/impl/ReportingAction.java`.

### Build scheduling and owner authority

- **Decision**: Schedule through `ParameterizedJobMixIn.scheduleBuild2` with `CauseAction`, `ParametersAction`, and webhook correlation metadata, resolving and checking the saved hook owner for every target. Ensure the queue uses that identity through queue-authentication integration; never use `SYSTEM` as a shortcut.
- **Rationale**: Jenkins' generic queue helper handles supported parameterized jobs and normal queue policy. `QueueItemAuthenticator` is the documented extension point for choosing the executable identity. Explicit `Item.BUILD` checks preserve normal permissions for the hook's own and additional jobs.
- **Alternatives considered**: Call a job's remote build endpoint; rejected because it is an HTTP build API with separate auth/crumb behavior and poor multi-target atomic tracking. Schedule as the ingress caller or `SYSTEM`; rejected because the provider is not a Jenkins user and this would violate hook-owner authority.
- **Evidence**: `core/src/main/java/jenkins/model/ParameterizedJobMixIn.java`, `core/src/main/java/jenkins/security/QueueItemAuthenticator.java`, `core/src/main/java/jenkins/security/QueueItemAuthenticatorProvider.java`, `core/src/main/java/hudson/model/ParametersAction.java`.

### Durable history, restart recovery and idempotency

- **Decision**: Keep bounded visible delivery records separate from job `config.xml`, under the owning job root. Guard `(hook ID, delivery ID)` admission with a per-hook synchronization boundary, atomically persist before acknowledging, and resume persisted pending records after startup. Retain newest records up to the configured per-hook cap, while retaining compact deduplication tombstones after old visible records are pruned.
- **Rationale**: Rewriting job configuration for every request would couple runtime delivery load to the user-managed settings document. A separate store supports persistent history, deduplication during concurrent/retried processing, recovery, and independent pruning. The tombstone index is necessary because the specification requires that an old provider ID never trigger a second build even after its full history record ages out. Jenkins core uses `XmlFile` and `AtomicFileWriter` for durable state.
- **Alternatives considered**: In-memory-only delivery history or a transient executor queue; rejected because records must survive controller restarts and duplicates must remain suppressed. One ever-growing job config property; rejected because it causes noisy writes and unbounded config growth.
- **Evidence**: `core/src/main/java/hudson/XmlFile.java`, `core/src/main/java/hudson/util/AtomicFileWriter.java`, `core/src/main/java/jenkins/fingerprints/FileFingerprintStorage.java`.

### Callback transport and build completion

- **Decision**: Correlate every queued build to its durable delivery; use an `@Extension` `RunListener` to persist completion results and invoke one callback after all scheduled builds finish. Use `ProxyConfiguration.newHttpClientBuilder()` for proxy-aware transport, redirects, timeout and retries.
- **Rationale**: `RunListener` is the controller-wide lifecycle extension point; existing listeners in core use it to react to completed runs. `ProxyConfiguration` already provides the configured proxy and Java HTTP client builder. Persisting the relation lets the result aggregate resume after restart.
- **Alternatives considered**: Block the inbound request until builds finish; rejected by the 200 ms acknowledgment target. Poll only in memory for queue futures; rejected because it loses completion state across controller restarts.
- **Evidence**: `core/src/main/java/hudson/model/listeners/RunListener.java`, `core/src/main/java/jenkins/triggers/ReverseBuildTrigger.java`, `core/src/main/java/hudson/ProxyConfiguration.java`.

### Callback destination validation

- **Decision**: Treat query-supplied callback URLs as untrusted because provider request signatures cover the body, not the query. Choose query override before callback mapping before the hook default, require HTTP(S) and no userinfo, and permit a dynamic destination only when its origin matches the configured hook callback or an administrator allowlist. Apply the same policy at each redirect hop.
- **Rationale**: A public webhook URL can be called with a modified query string even without a valid provider signature. Sending a callback to that URL would create a controller-side request to an attacker-selected destination. The allowlist keeps legitimate dynamic callback integrations possible while preventing the endpoint from acting as an open proxy to arbitrary controller-reachable services.
- **Alternatives considered**: Send to every supplied URL; rejected because an unsigned query parameter could direct controller requests to internal services. Ignore all delivery-specific URLs; rejected because FR-015 requires them.
- **Evidence**: Provider signature contracts in `spec.md` FR-006 authenticate request bodies; Jenkins callback transport uses `core/src/main/java/hudson/ProxyConfiguration.java`.

### CLI and automation compatibility

- **Decision**: Add CLI operations as `@Extension` `CLICommand` classes; expose programmatic Stapler operations from the job action; represent hooks as normal bindable job-property data and store credentials as Jenkins `Secret`.
- **Rationale**: Jenkins core's CLI uses `CLICommand` extensions, and job config XML is already the automation round-trip surface. Secret values remain encrypted in persisted job configuration, while dedicated read projections omit them. The standard job property model is compatible with job-definition systems that configure descriptors and with Configuration as Code's model binding.
- **Alternatives considered**: Add an external REST service or a new standalone executable; rejected because Jenkins already supplies authenticated UI, CLI, and remote API channels. Plain-text tokens in exported listing beans; rejected because they could expose reusable credentials.
- **Evidence**: `core/src/main/java/hudson/cli/CLICommand.java`, `core/src/main/java/hudson/cli/GetJobCommand.java`, `core/src/main/java/hudson/model/BuildAuthorizationToken.java`, `core/src/main/java/hudson/util/Secret.java`.

## Feature Contract Choices

- Use the credential headers, event headers, delivery-ID headers, payload ref selectors, formats, body/value limits, retention defaults and callback policy exactly as specified in `spec.md` FR-006 through FR-024.
- Validate provider starter mapping fields against provider payload documentation: [GitHub webhook events and payloads](https://docs.github.com/en/webhooks/webhook-events-and-payloads), [GitLab webhook event payloads](https://docs.gitlab.com/user/project/integrations/webhook_events/), and [Bitbucket Cloud event payloads](https://support.atlassian.com/bitbucket-cloud/docs/event-payloads/). GitLab's current documentation also describes a newer signing-token mechanism; v1 follows the explicit specification's `X-Gitlab-Token` contract and supports entering a chosen GitLab secret.
- For SHA-256 signature formats and raw-body verification, follow the provider documentation: [GitHub validating webhook deliveries](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries) and [Bitbucket Cloud managing webhooks](https://support.atlassian.com/bitbucket-cloud/docs/manage-webhooks/). Where provider documentation evolves, the feature's explicit v1 requirements remain authoritative.
- Ship editable starter mappings where those fields exist: GitHub `BRANCH=$.ref`, `GIT_SHA=$.after`, `SENDER=$.sender.login`; GitLab `BRANCH=$.object_attributes.target_branch`, `GIT_SHA=$.checkout_sha`, `SENDER=$.user_username`; Bitbucket Cloud `BRANCH=$.push.changes[0].new.name`, `GIT_SHA=$.push.changes[0].new.target.hash`, `SENDER=$.actor.display_name`; Generic `BRANCH=$.ref`, `GIT_SHA=$.sha`, `SENDER=$.sender`.
- For unspecified HTTP outcomes, return `400` for malformed request data, `413` for oversized bodies and `503` with `Retry-After` when the bounded admission limit is reached; persist attributable outcomes. Accepted and disabled deliveries return `202`; repeated delivery identifiers return a duplicate response without scheduling work.
- Treat selector results as strings for scalar JSON values and compact JSON for object/array roots. Missing/null selector values produce no mapping. Query values override body mappings, then only target-declared parameters are submitted.
- Aggregate overall build result as the worst completed Jenkins result; report `NOT_BUILT` when no target build was queued. This resolves an unspecified callback aggregation rule consistently with Jenkins' result ordering.
- The repository targets Java 21 for this Jenkins core line, consistent with the official [Jenkins Java support policy](https://www.jenkins.io/doc/book/platform-information/support-policy-java/).
- Existing PRD decisions make the Generic preset ready-to-use and keep legacy remote-trigger behavior active after conversion. Use those as design inputs; do not add sample-send UI, history export, Bitbucket Data Center preset, forge status reporting or folder-level hooks.

## Clarifications

None remain. The source specification is sufficiently concrete; choices for unspecified queue saturation, JSON selector serialization, and aggregate callback result are recorded above.
