# Research: Inbound Webhook Triggers

## Decisions

### Jenkins integration point

**Decision**: Store hook configuration in a `JobProperty` and expose configuration/history through a job action. Register the inbound receiver as an `UnprotectedRootAction` with a `CrumbExclusion` limited to `/webhook/`. Use `StaplerRequest2`/`StaplerResponse2`, `@POST` on the public receiver, and explicit permission checks on management routes.

**Rationale**: `Job` owns the property list and its config submit path rebuilds and saves properties, so the feature participates in normal job configuration persistence. A root action matches the required stable endpoint regardless of job path. The receiver is intentionally called without Jenkins cookies, so it needs a narrowly scoped crumb exclusion; the hook secret is its authentication mechanism. Management remains under Jenkins permissions and CSRF protection.

**Alternatives considered**: A `Trigger` is conventional for older trigger types, but its configuration path is more closely tied to `AbstractProject` and would not naturally cover the required range of buildable jobs. A job-relative URL would not match `/webhook/<hook-id>/`. A broad CSRF exemption would expose unrelated Stapler endpoints and is rejected.

**Local references**: [`Job.java`](../../core/src/main/java/hudson/model/Job.java), [`JobProperty.java`](../../core/src/main/java/hudson/model/JobProperty.java), [`AbstractProject.java`](../../core/src/main/java/hudson/model/AbstractProject.java), [`ReportingAction.java`](../../core/src/main/java/jenkins/security/csp/impl/ReportingAction.java), [`CrumbExclusion.java`](../../core/src/main/java/hudson/security/csrf/CrumbExclusion.java).

### Build scheduling and run-as identity

**Decision**: Schedule through `ParameterizedJobMixIn.ParameterizedJob.scheduleBuild2` with a dedicated serializable webhook cause and a `ParametersAction`. Add a `QueueItemAuthenticator` implementation that identifies webhook builds from their cause and resolves the recorded hook owner. Verify the owner's `Item.BUILD` permission for the primary job and every additional target immediately before scheduling. Record denied or missing targets as per-target failures and continue processing other authorized targets.

**Rationale**: Jenkins' queue is the supported build scheduling boundary and carries actions and causes into queued/running builds. Request-thread impersonation alone cannot establish the identity later used by an executor; the queue authenticator is designed to choose that identity. Persisting only a user ID and delivery identifiers keeps queue metadata serializable and restart-safe. No system-identity fallback is allowed.

**Alternatives considered**: Calling job-specific `doBuild` methods bypasses normal queue abstraction and makes the feature depend on individual job implementations. Scheduling as `SYSTEM` would exceed the hook owner's authority. Depending on the anonymous HTTP request authentication would be unreliable after asynchronous dispatch.

**Local references**: [`ParameterizedJobMixIn.java`](../../core/src/main/java/jenkins/model/ParameterizedJobMixIn.java), [`QueueItemAuthenticator.java`](../../core/src/main/java/jenkins/security/QueueItemAuthenticator.java), [`Tasks.java`](../../core/src/main/java/hudson/model/queue/Tasks.java), [`ParametersAction.java`](../../core/src/main/java/hudson/model/ParametersAction.java), [`BuildCommand.java`](../../core/src/main/java/hudson/cli/BuildCommand.java).

### Hook lookup and hook lifecycle

**Decision**: Give each hook a cryptographically random 128-bit-or-better identifier and maintain a persistent controller registry from ID to job full name and hook ID. Update the index when a hook is created, edited, deleted, its job is copied, or its job is renamed; rebuild it from job properties during startup to repair stale state. Assign a fresh hook ID to copied hooks so the source and copy cannot share an endpoint.

**Rationale**: The URL must be unique and stable, and the public request must resolve a job without scanning the complete item tree at delivery time. A separate registry is an index only; the job property remains the source of truth. Rebuilding on startup and responding to item lifecycle events keep the lookup resilient to job operations.

**Alternatives considered**: Searching every job on each delivery is simple but scales with controller item count. Storing hook configuration globally would weaken job config export/import and introduce a second source of truth. Keeping an ID across copied jobs would create ambiguous routing and expose the source hook to copied-job changes.

**Local references**: [`ItemListener.java`](../../core/src/main/java/hudson/model/listeners/ItemListener.java), [`Job.java`](../../core/src/main/java/hudson/model/Job.java), [`GlobalConfiguration.java`](../../core/src/main/java/jenkins/model/GlobalConfiguration.java).

### Request authentication and provider parsing

**Decision**: Verify HMAC signatures over the exact received bytes, before decoding or parsing. Compare the full expected and supplied proof using a constant-time byte comparison. GitHub uses `X-Hub-Signature-256` (`sha256=` hex); Bitbucket Cloud uses `X-Hub-Signature` (`sha256=` hex); Generic uses the documented Jenkins header `X-Jenkins-Webhook-Signature` (`sha256=` hex); GitLab uses constant-time comparison of `X-Gitlab-Token` with its configured secret, as required by this feature spec. Keep provider event and delivery identifiers in provider-specific adapters.

**Rationale**: Reformatting JSON or parsing form data before verifying a body MAC changes bytes and can invalidate signatures. Constant-time comparison avoids leaking which parts of a signature matched. The provider-specific formats are not interchangeable. GitHub documents body HMAC-SHA256 in `X-Hub-Signature-256`; Bitbucket documents raw-body HMAC in `X-Hub-Signature`; GitLab documents both the legacy plain token and a newer signing-token mechanism.

**Alternatives considered**: Comparing parsed payloads is incorrect for body signatures. Accepting GitHub's legacy SHA-1 header instead of its SHA-256 header weakens verification. Automatically changing the GitLab preset to signing-token verification would contradict FR-003, which explicitly requires the configured GitLab token; support for GitLab's newer signing-token mode can be a compatible later extension.

**Provider references**: [GitHub delivery validation](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries), [GitHub event headers and form payloads](https://docs.github.com/en/webhooks/webhook-events-and-payloads), [Bitbucket Cloud webhook validation](https://support.atlassian.com/bitbucket-cloud/docs/manage-webhooks/), [Bitbucket Cloud event headers](https://support.atlassian.com/bitbucket-cloud/docs/event-payloads/), [GitLab webhook docs](https://docs.gitlab.com/user/project/integrations/webhooks/).

### Delivery durability, acknowledgement, and duplicate handling

**Decision**: Persist one record per receipt beneath the owning job's root directory, using unique record IDs and atomic temp-file replacement. Keep `recordId` distinct from the stable provider `deliveryId`: retries can therefore be recorded as separate duplicate receipts while sharing the provider ID. Persist accepted work before returning `202`; then dispatch filtering and scheduling to a bounded worker pool. Retention pruning removes the oldest records per hook. On startup, resume pending deliveries and reconcile their causes against queued/completed builds before scheduling again.

**Rationale**: Jenkins' build queue is not a complete inbound request ledger. A job-local record survives controller restart and remains associated with job history. Rewriting a 500-entry history for every incoming request is avoidable; an individual atomically replaced record keeps the write bounded. The duplicate key is `(hookId, providerDeliveryId)` and remains active only while the corresponding receipt is retained, as specified.

**Alternatives considered**: An in-memory queue loses accepted work on restart. A single whole-history XML rewrite per request has growing write cost and increases the acknowledgement tail latency. A third-party database would add an unnecessary core runtime dependency. A delivery ID alone is not a record key because duplicate receipts and redeliveries each need their own history entry.

**Local references**: [`XmlFile.java`](../../core/src/main/java/hudson/XmlFile.java), [`AsyncPeriodicWork.java`](../../core/src/main/java/hudson/model/AsyncPeriodicWork.java), [`Timer.java`](../../core/src/main/java/jenkins/util/Timer.java), [`RunListener.java`](../../core/src/main/java/hudson/model/listeners/RunListener.java), [`Queue.java`](../../core/src/main/java/hudson/model/Queue.java).

### Secret storage and redaction

**Decision**: Persist hook secrets using Jenkins `hudson.util.Secret`, return cleartext only from the create operation, omit secrets from exported API/CLI listing fields, and redact signature/token headers before displaying history. Restrict configuration and changes to `Item.CONFIGURE`; history reads require `Item.READ`.

**Rationale**: Jenkins already provides encrypted serialization for secrets in configuration. A separate secret-hash-only storage cannot verify HMAC requests because HMAC needs the original key. Permission checks plus response redaction prevent ordinary job readers from retrieving the configured key or request proof.

**Alternatives considered**: Plain XML fields expose credentials in home backups and config exports. Returning the secret in every listing contradicts FR-004. Hash-only storage cannot support the specified signed-body proof.

**Local references**: [`BuildAuthorizationToken.java`](../../core/src/main/java/hudson/model/BuildAuthorizationToken.java), [`Secret.java`](../../core/src/main/java/hudson/util/Secret.java), [`AbstractItem.java`](../../core/src/main/java/hudson/model/AbstractItem.java).

### Callback transport and destination checks

**Decision**: Use Jenkins' proxy-aware `ProxyConfiguration` HTTP client. Set the per-attempt timeout from global configuration, cap the response body at 4 KB, and retry only server errors and connection failures up to three times after the initial attempt. Require HTTP or HTTPS, reject URI user-info, follow redirects with a bounded redirect loop, and validate each redirect destination against any administrator-configured host allow-list. Keep the default allow-list unset to preserve the spec's use of internal portals.

**Rationale**: Jenkins already owns proxy configuration and has a standard HTTP client builder. Callback URLs may come from payloads or query parameters, so rejecting unsafe URI forms and checking every redirect protects the controller without removing the internal callback use case. Bounded response reads and redirect count keep callback work bounded.

**Alternatives considered**: A raw `HttpClient` ignores configured proxy settings. Unbounded retries delay history finalization. Blind automatic redirects cannot apply destination checks at each hop. Blocking all private destinations by default could make configured internal callback services unusable; administrator host restrictions allow stricter deployments.

**Local references**: [`ProxyConfiguration.java`](../../core/src/main/java/hudson/ProxyConfiguration.java), [`GlobalConfiguration.java`](../../core/src/main/java/jenkins/model/GlobalConfiguration.java).

### User-visible integrations and telemetry

**Decision**: Use job actions and Stapler's selected `@Exported` properties for API details, `CLICommand` extensions for the named CLI operations, and an `@Extension` `GlobalConfiguration` for worker count, retention, callback timeout, host restrictions, and feature visibility. Publish operational measures through an administrator-only diagnostics/API view. Use the standard job property for config export/import; leave Job DSL and Configuration-as-Code adapter work to their respective external plugin repositories.

**Rationale**: These are the repository's existing extension points. Core's `jenkins.telemetry` sends product telemetry and is not a local metrics surface. This checkout does not contain the Job DSL or Configuration-as-Code plugin implementations.

**Alternatives considered**: A custom management framework or a mandatory third-party metrics dependency would widen the core change. Claiming full DSL/CasC integration from core alone would overstate what this repository can implement or validate.

**Local references**: [`CLICommand.java`](../../core/src/main/java/hudson/cli/CLICommand.java), [`GetJobCommand.java`](../../core/src/main/java/hudson/cli/GetJobCommand.java), [`GlobalBuildDiscarderConfiguration.java`](../../core/src/main/java/jenkins/model/GlobalBuildDiscarderConfiguration.java), [`Telemetry.java`](../../core/src/main/java/jenkins/telemetry/Telemetry.java).

### Remote-build token conversion

**Decision**: Offer conversion on eligible `AbstractProject` jobs only when their legacy remote-build token is configured. Create a Generic hook whose HMAC key is the existing token, reveal it in the one-time conversion response, and leave the existing `authToken` and remote-build endpoint in place. Keep legacy remote triggering supported through at least the 2028 LTS release.

**Rationale**: `AbstractProject` owns the existing token and build authorization path. Reusing the token avoids an immediate provider-side credential rotation, while leaving the old trigger intact lets senders migrate on their own schedule. The new Generic endpoint authenticates a body signature; it does not change or emulate the old query-token route.

**Alternatives considered**: Replacing the old token would interrupt existing remote-build clients and violate FR-025. Reusing the token as a raw query token on the new route would fail to provide the Generic signed-body proof required by FR-003.

**Local references**: [`AbstractProject.java`](../../core/src/main/java/hudson/model/AbstractProject.java), [`BuildAuthorizationToken.java`](../../core/src/main/java/hudson/model/BuildAuthorizationToken.java).

## Resolved Planning Unknowns

- **Project language, build, and test conventions**: Java core module, Maven multi-module build, JUnit Jupiter and JenkinsRule integration testing.
- **Hook persistence and endpoint route**: JobProperty plus persistent hook-ID index; unprotected `/webhook/<id>/` receiver with a narrowly scoped crumb exclusion.
- **Owner identity in asynchronous work**: QueueItemAuthenticator keyed by a serializable webhook cause, with per-target `Item.BUILD` authorization checks.
- **Provider signatures and payload behavior**: Provider adapters verify raw-byte proofs; GitHub form-encoded `payload` is parsed only after signature validation; Generic missing event defaults to `trigger`.
- **History and retry durability**: Individual atomic delivery records, stable provider ID for duplicate detection, separate receipt ID, retention pruning, and pending-work recovery.
- **Callback security and transport**: Jenkins proxy-aware client, scheme/user-info checks, bounded redirects rechecked against optional administrator host restrictions.
- **Spec-defined redelivery authority**: Honor read-access redelivery and explicitly treat it as an audited, owner-authorized build capability.
- **Core versus plugin responsibility**: Implement core serialization/API seams here; verify DSL and CasC integration in their plugin repositories.
