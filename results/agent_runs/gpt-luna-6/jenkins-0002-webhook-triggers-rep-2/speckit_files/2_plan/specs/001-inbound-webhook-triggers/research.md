# Research: Inbound Webhook Triggers

This research resolves implementation choices left open by the feature specification. The recommendations use patterns found in this Jenkins checkout; they do not introduce an external runtime dependency.

## Hook configuration and job coverage

**Decision**: Represent each job's hook list and hook audit history with a persisted `JobProperty` applicable to `Job<?, ?>`. Supply a property action for the job's Webhooks/Deliveries pages and keep configuration in the standard job XML.

**Rationale**: `Job` is the common base for Jenkins job families, and `JobProperty` is the existing persisted/configurable extension point that can contribute job actions. A `Trigger` is not universal: trigger configuration is tied to the trigger-capable item APIs. Property persistence also provides config export/import round-tripping.

**Alternatives considered**: Put hook definitions directly on `AbstractProject` (misses other job families); model hooks as `Trigger` objects (same coverage problem and lifecycle does not fit inbound delivery storage); install a separate plugin (adds an unnecessary component boundary for a feature explicitly requested in this Jenkins core checkout).

**Repository evidence**: `core/src/main/java/hudson/model/Job.java`, `core/src/main/java/hudson/model/JobProperty.java`, `core/src/main/java/hudson/model/ParametersDefinitionProperty.java`, and `core/src/main/java/hudson/triggers/Trigger.java`.

## Inbound route and request acknowledgment

**Decision**: Add a POST-only `UnprotectedRootAction` endpoint at `/webhook/{hookId}`. Resolve the opaque random hook ID without exposing job names. Apply a strict 5 MB body cap while reading; accept JSON and GitHub's URL-encoded `payload=` form only; check provider authentication before asynchronous processing. Return 404 for an unknown ID, 403 for missing/invalid proof, 400 for malformed JSON, 413 for an oversized body, and 415 for unsupported content type. Do not require a Jenkins crumb on this public endpoint; provider signature/token verification is its request authentication.

For a valid, enabled request, normalize headers/body and reserve its delivery ID under a per-hook lock, durably store the accepted record, enqueue it, and then return 202 with that ID. A valid delivery for a disabled hook is recorded and acknowledged with 202 without dispatch. Store only masked authentication-header values in inspectable delivery data. Use a constant-time comparison for token/signature checks.

**Rationale**: A root-level opaque-ID route meets providers' fixed callback URL needs and avoids exposing job names for unknown IDs. The durable reservation before 202 makes concurrent duplicates race on one authoritative key and lets the dispatcher resume queued work after restart. A bounded controller executor keeps build scheduling and callback I/O off the HTTP request thread.

**Alternatives considered**: Put the route directly under the job URL (reveals job names and complicates opaque hook ID lookup); acknowledge before persisting (can lose an accepted delivery on restart); do all mapping/build scheduling in the request (violates the acknowledgment budget under load).

**Repository evidence**: Existing public root actions include `core/src/main/java/jenkins/health/HealthCheckAction.java` and `core/src/main/java/jenkins/agents/WebSocketAgents.java`. Stapler endpoints and POST restrictions use the APIs already present in core.

## Delivery history, concurrency, and restart recovery

**Decision**: Store each hook's bounded delivery records below the current job root directory, partitioned by opaque hook ID. Update records and the deduplication index atomically under per-hook synchronization; cap each hook at its configured retained count (500 by default). Rebuild the ID index on load. Persist accepted/queued/in-progress records and resume incomplete accepted work during controller startup. Evict old delivery records and their IDs together.

**Rationale**: Delivery history is high-churn and bounded separately from relatively low-churn job configuration. Job-root storage follows job moves and survives controller restart. Atomic ID reservation prevents duplicate processing even when identical provider requests arrive concurrently. Retention defines the deduplication window as the spec requires.

**Alternatives considered**: Rewrite job `config.xml` for every webhook request (couples history to configuration and causes unnecessary writes); keep history only in memory (loses it on restart and breaks durable deduplication); use an external database/queue (not present in this core feature's dependency model).

## Build scheduling and authority

**Decision**: Resolve each target by full job name, check the stored hook owner's current `Item.BUILD` permission for that target, and schedule through `ParameterizedJobMixIn.scheduleBuild2` with parameter and cause/owner actions. A core `QueueItemAuthenticator` recognizes only webhook queue actions and resolves the owner's current Jenkins authentication for execution. Missing users or revoked permission produce a recorded target failure; never use SYSTEM or another user's permissions. Filter parameters against each target's `ParametersDefinitionProperty` before constructing its `ParametersAction`.

**Rationale**: Scheduling occurs after the unauthenticated request returns, so request-thread authentication cannot carry authority safely. Jenkins exposes an explicit queue authentication extension point that can inspect queued actions. The existing scheduling API applies standard queue behavior, while explicit parameter filtering satisfies heterogeneous fan-out targets.

**Alternatives considered**: Schedule directly inside the public request handler; impersonate SYSTEM; store only a username in a cause without queue authentication; use the legacy build token API (does not provide per-hook owner authority or the requested mapping/fan-out behavior).

**Repository evidence**: `core/src/main/java/jenkins/model/ParameterizedJobMixIn.java`, `core/src/main/java/jenkins/security/QueueItemAuthenticator.java`, `core/src/main/java/hudson/model/Queue.java`, `core/src/main/java/hudson/cli/BuildCommand.java`, and `core/src/main/java/hudson/model/BuildAuthorizationToken.java`.

## Provider normalization, filtering, and mapping

**Decision**: Use a small provider adapter interface that extracts event, delivery ID, ref, sender, and default parameter mappings from the authenticated request. Preserve the original body bytes for HMAC validation, then parse JSON. Verify GitHub and Bitbucket HMAC-SHA256 signatures against the raw body and compare GitLab's `X-Gitlab-Token` to the configured secret in constant time. For Generic, use `X-Jenkins-Signature` HMAC-SHA256 and `body.event` (default `trigger`). Use the exact provider headers/ref paths in FR-008 and FR-011. If a provider event header is absent, use the preset's documented default and record the effective event.

Implement mapping paths as a bounded scalar selector supporting `$`, named properties, array indexes, and quoted property names; omit missing, unsupported, or non-scalar values with a diagnostic reason. Convert scalar values to text and cap each at 4 KB. Define ref glob matching as a case-sensitive whole-string match with `*` and `?` wildcards; no regular expressions, recursive descent, or JSONPath filters. Apply query parameters after mapped values so query names take precedence. Parse GitHub form payload as one URL-decoded `payload` JSON field.

**Rationale**: A constrained selector meets the requested path forms while keeping configuration predictable and easy to validate. Separating request-authenticating adapters from common filtering/scheduling logic limits provider-specific branching.

**Alternatives considered**: Add a general JSONPath dependency (more expressive than needed and creates path/version semantics); accept arbitrary regex for refs (harder to review and risks expensive matching); parse a provider body before signature verification (does not authenticate the received bytes).

## Build completion and callbacks

**Decision**: Persist each scheduled target/build association with the delivery and use a `RunListener` completion callback (finalized stage) to update it and determine when all build attempts have completed. Dispatch callback HTTP from a separate bounded worker path, not on a build-listener thread. Select the callback URL by query parameter, mapped body parameter, then hook default. Require HTTP or HTTPS; reject user-info and malformed URLs; revalidate redirect destinations as HTTP(S). Use Jenkins' configured `ProxyConfiguration` client, ten-second default timeout, redirects, and up to three back-off retries for connection failures or server errors (do not retry other 4xx responses). Persist final status, latency, and no more than 4 KB of response text.

**Rationale**: Build completion is asynchronous and may occur after restart; storing run identities allows aggregate completion state to be reconstructed. The listener should not block executor/build completion on network activity. Jenkins' proxy-aware HTTP facilities honor controller configuration.

**Alternatives considered**: Block one dispatcher worker waiting on every build future (ties up workers for arbitrary build duration); issue callbacks on each run completion (violates the one-result-after-all-builds contract); use raw `URL.openConnection` (bypasses configured Jenkins proxy handling).

**Repository evidence**: `core/src/main/java/hudson/model/listeners/RunListener.java` and `core/src/main/java/hudson/ProxyConfiguration.java`.

## Management, global settings, and migration

**Decision**: Put job mutations and delivery views behind job actions with explicit `Item.CONFIGURE`/`Item.READ` checks. Provide documented JSON routes for listing, creation, deletion, delivery details, and redelivery, plus `CLICommand` support. Creation/regeneration returns the secret once; list/detail APIs omit it. Put instance-wide enablement, dispatcher worker count, history default, and callback timeout in an `@Extension` `GlobalConfiguration`. Conversion reads the existing `BuildAuthorizationToken` secret into a Generic hook owned by the converting user and leaves the legacy option intact.

**Rationale**: This follows Jenkins' job action, Stapler, CLI, and global settings patterns and enforces the differing permissions specified for configuration versus read/redelivery. The legacy token is already stored as `hudson.util.Secret`; conversion can preserve compatibility without changing remote-trigger behavior.

**Alternatives considered**: Require users to edit XML manually; expose secrets in normal API exports/listings; replace or clear the old token during conversion; put global dispatcher settings on individual jobs.

**Repository evidence**: `core/src/main/java/hudson/cli/CLICommand.java`, `core/src/main/java/hudson/model/BuildAuthorizationToken.java`, and `core/src/main/java/jenkins/model/GlobalConfiguration.java`.

## Validation approach

**Decision**: Cover provider parsing/signatures, scalar path selection, glob matching, secret masking, retention, atomic concurrent deduplication, and callback policy with core tests. Use Jenkins controller integration tests for job-property XML round-tripping, permission checks/ownership, async restart recovery, fan-out, callback aggregation, UI/API/CLI flows, and legacy conversion. Validate the 200 ms acknowledgement target under 50 requests/second using a controller-level load scenario; do not infer that target from unit tests.

**Rationale**: The feature crosses model persistence, public HTTP, queue security, and asynchronous work, so it requires both focused tests and controller-level tests. The performance criteria needs measurement under load.

**Alternatives considered**: Unit tests alone (cannot prove permission/authentication and restart behavior compose correctly); manual validation alone (cannot reliably exercise concurrency or retention boundaries).
